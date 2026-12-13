# Round 48 · An image host with a checkout: param with gjallarhorn and current code

Source: the developer's order of 2026-12-07, "Setup param properly with gjallarhorn and ability to run heimdall",
and their answers that day (all four recommended):

1. param's code: **a checkout over the image.** param (CentOS 7, glibc 2.17) can run only the image; its image is at
   1a4ff54, 32 commits old. Since then nothing it compiles from has changed (`framework/apps`, `modules`, `env`,
   `gjallarhorn.sh`: no diff); only the runner, the shim's bash 4.2 guard and a recipe line. So a checkout bound
   over `/opt/heimdall` runs the current code on the image's stack and apps. Updating param becomes `git pull`.
2. **Push main**, then clone on param and `git pull --ff-only` on hpc.
3. **gjallarhorn in Heimdall's rc block**, for an image host, written by `--install-shim`.
4. **The slow suite** after this work, if no other pytest runs.

## Facts read first

- The shim (`recipes/platforms/container/shim.sh`) binds no checkout; `launch.sh --image … --dev` does, but has no
  Slurm relay, so it cannot drive `--with slurm`.
- The image has no git. `record.git_state` then gives the image's revision label. With a checkout bound over it, that
  would name code that did not run: the shim must read the checkout's revision on the host (param has git) and pass it in.
- A job's script runs `exec <shim> run …`, so a default baked into the shim reaches every job too.
- `utils check` of a real study's work dir takes 13.5 min on param, 8.8 min on the lab PC: slow, not stuck.

## Steps

- **P0 · The shim's checkout.** `dev=${HEIMDALL_DEV-@DEV@}` in the shim; if set, its `launch.sh` must exist; it is
  bound over `/opt/heimdall`; its revision and dirtiness are read on the host and passed as `HEIMDALL_DEV_REVISION`
  (`<sha>` or `<sha>+dirty`). `launch.sh --install-shim DIR [--dev CHECKOUT]` fills `@DEV@`. `git_state` of an image
  with no git takes `HEIMDALL_DEV_REVISION` before the label, and names the image. Check: test_image, test_record.
- **P1 · gjallarhorn on an image host.** `shellrc.block(..., shim=PATH)`: `gjallarhorn [title]` goes to the title's
  work dir (from workdirs.toml, in a subshell) and opens the image's gjallarhorn shell through the shim (the relay
  served while it is open); inside the image it sources the image's `gjallarhorn.sh`. No `bifrost` (the image is
  read-only). `shellrc.py` runs as a script to install it; `--install-shim DIR --shell` calls it. Check: test_shellrc,
  test_image.
- **P2 · param.** Push. Clone Heimdall to `~/Github/Heimdall`. Install the shim from the checkout through the image
  (`apptainer exec --bind <checkout>:/opt/heimdall lab.sif /opt/heimdall/launch.sh --install-shim ~/bin --dev
  <checkout> --shell`), back up `~/bin/heimdall` and `~/.bashrc` first. Recognise the Brookhaven work dir. Check:
  `heimdall u-env where` and `heimdall runs` through the shim, `gjallarhorn Brookhaven` in a login shell, the record's
  revision.
- **P3 · hpc** `git pull --ff-only`; its running submission untouched. **P4 · the slow suite**, alone.

## Progress

- 2026-12-07: planned.
- 2026-12-07: P0 and P1 done, one commit (both live in launch.sh's install): 884 passed (shellrc, image, groups,
  imports, docs, site). Each new test failed on the old code first.
- 2026-12-07: P2 done on param. `~/bin/heimdall` and `~/.bashrc` backed up (`.bak-20261207`); Heimdall cloned to
  `~/Github/Heimdall`; the shim installed through the image with `--dev ~/Github/Heimdall --shell`; Brookhaven
  recognised. Two findings fixed in f9bad7b, each with a test that failed first: install's `sed` emptied the shim's
  `@DEV@` guard too, so a baked-in checkout was dropped; `where` said "(uncommitted changes)" of any image's Heimdall
  (no git there). Checked on param: `where` says `f9bad7b… (the checkout … over the image …)`; `/opt/heimdall` holds
  round 47's files; `runs --help` has `--sync`; `gjallarhorn Brookhaven` from a login shell opens the image's shell in
  the work dir and returns to `~` after; `sinfo` answers from inside the image through the relay.
- 2026-12-07: `[clients.lab]` on param not done: param has no ssh profile for the lab PC, and the reach test to its
  address hung. After it, param's shared ssh connection was gone and a new one needs the developer's login.
- 2026-12-07: P3 held. hpc's submission 179404 still has tasks 6–8 pending, and its finish and sync jobs: pulled
  now, they would run the new code, and the sync job's script (old code) calls `heimdall run … --sync`, which round 47
  removed. Pull once it has ended. hpc's untracked files do not collide with HEAD.
- 2026-12-07: P4 slow suite at 36c8c3b (round 47 and 48 both in it): 170 passed, 0 failed (27 min 22 s), alone.
- 2026-12-07: `[clients.lab]` on param dropped, by the developer's choice: param reaches neither the lab PC
  (172.19.7.227:22) nor hpc by ssh, so it cannot push. Its Runs come to the lab by `heimdall retrieve param`. The lab PC
  lost its direct route to param the same day (both ports time out; hpc still reaches it): the lab's `~/.ssh/config`
  gained `param-via-hpc` (ProxyJump hpc) and `[sites.param] ssh = ["param", "param-via-hpc"]`, both backed up first.
  `heimdall site do param -- u-env where` answered through it in 18 s, and the site keeps that profile first.
- 2026-12-13: P3 done by round 54 P7's pull: hpc at `b5d8c250` (it had been at `320e2640` since 2026-12-09, past round 47's and 48's commits); no submission running. **Round 48 done; waiting for review.**
