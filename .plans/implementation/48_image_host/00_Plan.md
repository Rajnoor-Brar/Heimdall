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
