---
id: live-image-route
summary: design 19 P3 as built: the program root ($HIMINBJORG_IMAGE) apart from the state root ($HIMINBJORG)
affects: cluster, environment, scale
code: framework/runner/paths.py, gjallarhorn.sh, env/heimdall_env.sh, launch.sh, recipes/platforms/container/heimdall.def
issue: none
---

# The image route (live)

## Now holds

- **Two roots** (round 46 P12.2, design 19 P3 step 3). The program root is what runs: inside an image, its own Himinbjorg (`$HIMINBJORG_IMAGE`, `/opt/himinbjorg`, read-only, set by `heimdall.def`'s `%environment`), else Himinbjorg. The state root is what is kept, always `$HIMINBJORG`, the host's: `runs/`, `workdirs.toml`, `machine.toml`, `tools/`, `style.toml`, `images/`, `forge/`. `paths.program_root()` gives the first; `stack_dir`, `installs_dir`, `apps_dir` follow it; `forge_dir` inside an image is the state root's `forge/`. `gjallarhorn.sh` loads the stack, apps and base from the program root, and `HEIMDALL_FORGE` from the state root inside an image. `env/heimdall_env.sh` sources the program root's `machine.sh`, the image's own lines, not the host's. `launch.sh` looks for the stack in the program root. The image's `%environment` keeps a `$HIMINBJORG` passed in, else its own.
- **An identity reads the same in and out of an image.** The program root is one more form of `{machine}` in `paths.portable_texts`. Its stack and apps are `{stack}` and `{apps}` as anywhere. Image binaries are the image's own: `heimdall.def` builds its own stack, so a point made in an image pools only with points of the same image (see Stable pages need).

## Decisions

## Stable pages need

- `environment`, `layout`: `$HIMINBJORG_IMAGE`, the program root apart from the state root.
- `scale` § images, and design 19 P3's "the only stack whose binaries are the lab PC's own": the image builds its own stack in Ubuntu 24.04, so its binaries are not the lab PC's. Its points pool with each other (the same image on any machine), not with the lab PC's native ones.
