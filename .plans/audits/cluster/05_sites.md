# 05 · Two real sites, probed (2026-12-02)

Read from each login node over one ssh session (no download, nothing installed). `hpc` also ran the CPU benchmark (`~/cpu_test/`).

| | `hpc` (IIT Mandi) | `param` |
|---|---|---|
| OS, glibc, kernel | Rocky 8.10, **2.28**, 4.18 | CentOS 7, **2.17**, 3.10 |
| Python on the login node | 3.6.8 | **none** (modules: IntelPython 3.7, DL-Conda 3.7) |
| git, gcc, bash | 2.43, 8.5, 4.4 | **1.8.3** (no `git -C`), 4.8.5 (module gcc 12, 13), 4.2 |
| Slurm | 23.11, `CR_CORE`, task/cgroup + affinity, sacct on | 20.11, `CR_CORE`, task/cgroup with **`ConstrainCores = no`**, `TaskAffinity = no`, sacct on, `PrivateData = none` (every user's jobs visible), backfill |
| Partitions, account | `day` (1 d) · `week` · `serial` · …; account `gen` | `standard` (10 d) · `cpu` · `hm` · `gpu`; account `iitmandi` |
| `--mem` | **refused**: nodes report 1 MB | not tried |
| Container runtime | none installed; user namespaces **on** (512888) | `module load apptainer/1.2.5`, **setuid** (`starter-suid` root, `allow setuid = yes`); user namespaces **off**, no subuid: run only, never build |
| conda-forge, prefix.dev, PyPI, GitHub, LHAPDF | reachable | reachable |
| Home | ext4 `/users/home` on the login node `n199`, its NFS server; the nodes mount it NFS v3, `local_lock=none` (probed 2026-12-02: locks cross between nodes, not with `n199`); no quota for `v25034` (`quota -v`: limits 0, 3.3 GB used, 2026-12-02); the site's quota policy unknown to the developer (2026-12-02); a web report ("HPC Clusters and IIT Mandi", 2026) claims 8 GB soft / 10 GB hard, which this account does not have. Scratch `/sd/scd/$USER`: GlusterFS, 5 TB, on the login node and (per the report) the nodes | Lustre `/home`, mounted **`flock`**; Lustre `/scratch`. Quotas, the developer's word (2026-12-02): home 50 GB, scratch 200 (unit to confirm); the report's 10 GB home and 2 TB scratch are wrong for this account |
| Node CPUs | 8–64 a node, no SMT; 1-thread speed varies 1.6× (E5620 vs E5-2650 v4) | 48 a node (2 × 24, no SMT), Xeon Platinum 8268 on each seen (cn030, cn044, cn051, cn064); 1-thread speed alike (240–260 s); 80 on the login node |
| Restrictions | — | ssh session count limited; no VS Code server. The CAPTCHA, OTP and password steps are a password login's; a public-key login skips them (the developer's word, 2026-12-02; `ssh -o BatchMode=yes param` reached `login01`). With a key, rsync and ssh from a client need no ControlMaster for authentication |
| glibc, OS | 2.28 (the probe, login and node) | 2.17, CentOS Linux 7 (`ldd --version` on `login01`, 2026-12-02): conda-forge packages built for glibc 2.28 will not install there |

## What follows from it

- **F1 · `param` cannot take the open build as it is configured.** The base's sysroot is the newest the solve allows, and the solve assumes pixi's default floor, glibc 2.28 (`recipes/base.toml:66-68`; Heimdall writes no `system-requirements`); the OS has 2.17. **Corrected 2026-12-02:** not impossible: with `system-requirements` libc 2.17 the solve would take conda-forge's CentOS 7 builds (older; the base already takes a 2.17 sysroot when a ready-made ROOT pins it). Untested: a pixi solve on `param` (a download: pixi, about 25 MB, and conda-forge's repodata) decides it. If it fails, the image (I-86): planning inside the image too, since the login node has no Python of its own; I-86 also closes C2.
- **F2 · The open build's bootstrap needs a Python the sites lack.** · closed P4 (on `hpc` at P6) `build_stack.py` says 3.11+ or tomli (`build_stack.py:59-60`), and it uses `:=` and `str.removeprefix` (3.9+). `hpc` has 3.6, `param` none. pixi is fetched as a static musl binary (`build_stack.py:615`), which runs anywhere, so a small shell bootstrap could fetch pixi first and run `build_stack.py` with a pixi Python. No site Python needed.
- **F3 · The image has no git.** `heimdall.def` installs python3, ca-certificates, bzip2 and xz-utils (`%post`), and `/opt/heimdall` is a copied tree, not a repository. The image's labels carry the revision, and `record.git_state` (`record.py:453-465`) returns `{}` there without failing; `image.inside()` records the image's labels for provenance. Probably fine as it is; to confirm that a record made inside an image names the revision.
- **F4 · Locks across nodes: `param`'s Lustre is mounted `flock`**, so C6 should hold there; `hpc`'s home has to be seen from a node first (A1).
- **F5 · The benchmark:** the allocation is a hard limit (CPU time ÷ wall never above the CPUs asked for); extra threads only share those cores; a program counts the whole node (C1 confirmed on a real site).

## `hpc`'s queue, measured (2026-12-02, `~/cpu_test/`)

- **Limits** (QOS `normal`): 300 CPUs and 50 running jobs a user (an array task counts as a job), one node a job; `day` 1 day, MaxCPUsPerNode 64, `OverSubscribe=YES:4`.
- **`PrivateData = accounts,jobs,usage,users`:** `squeue` and `sacct` show your own jobs only; other users' pending jobs, which the scheduler holds gaps for, are invisible.
- **That day:** 34 of `day`'s nodes stuck `completing` for over an hour with every CPU idle (about 900 CPUs out, and a dozen nodes "not responding" since 13:03): a fault for the site. What was free: four idle 8-core nodes (n75, n76, n89, n91).
- **Waves:** 1–8 cores started at once; one 16-core job waited 25 min and was cancelled. 6×8, 12×4, and 4×8 + 6×4 each reached exactly 32 cores at once, on those four nodes; in the mixed wave the earlier-submitted 8-core jobs went first and every 4-core job waited 78 s.
- **Node speed:** the same work on one thread, 360 s (E5620) to about 200 s (Xeon Silver 4112): 1.8×. `[cluster] time` fits the slowest.
- **CPUs a program counts:** the whole node, never the allocation (8, 16, 24, 48 seen); the n75/n76/n89/n91 nodes have 16 logical CPUs of which Slurm offers 8.
- **Clocks:** n76 about 17 s behind the controller.
- **Pull and array, and 2-core jobs:** pull 4×8 + 8×4 vs an array of 40 × 4, 243 s vs 250 s, both 32 cores. 32 × 2 cores reached 36 at once, 8 × 4 + 16 × 2 reached 38, on n38, n87 and n118 besides the four.
- **Largest first, then small:** 4×8 then 16×2 reached 40 cores at once; 4×8 then 4×4 then 8×2 also 40. The 8s take the four whole free nodes, the small jobs the gaps beside them (n38: one 4 or two to three 2s; n87, n118: 2 each). Best of the day: +25 % over the 32 of every 8/4 mix.

## `param`'s nodes, measured (2026-12-03, `~/cpu_test/` there)

- **Limits:** our association is account and QoS `iitmandi`: `MaxTRESPU cpu=1000`, no running-job cap a user; `standard` 10 days, `cpu` and `hm` 4 days; `MaxArraySize` 1001. That day: of 149 nodes, 41 down or drained and 63 `unk*` (not responding); 8 partly used `cn` nodes held about 100 free CPUs, with 48- to 128-CPU jobs pending ahead (`Priority`, `Resources`).
- **The allocation is not a limit:** `ConstrainCores = no`, so every job may use all 48 CPUs (`Cpus_allowed_list` 0-47), and `nproc`, `hardware_concurrency()` and `sched_getaffinity` all say 48. Measured: 4 CPUs asked, 16 threads: 12.5 cores busy; 8 asked, 32 threads: 22.5; 16 asked, 64 threads: 31.8; 1 asked, 4 threads: 4.0. Threads past the request run on cores other jobs asked for, and others' threads on ours: a 1-CPU job on the crowded cn044 got 31 s of CPU in 214 s. Only `$SLURM_CPUS_PER_TASK` says what was asked for.
- **Compute nodes cannot compile:** on cn044, `/usr/include/features.h` is missing though `rpm -q glibc-devel` says installed; the gcc 13.1.0 module and Spack's gcc 14.2.0 both fail on `#include <cstdio>` there. Spack's `glibc@2.17` is an external at `/usr`, so Spack brings no headers. The login node has them. A conda base's sysroot carries its own headers, as an image does; the system's compilers work on the login node only. Seen on cn044 alone so far.
- **Two jobs killed:** the first 1- and 2-CPU benchmark jobs ended `FAILED 0:9` (their batch step `CANCELLED`, about 2 MB resident, no reason in sacct) after 3.5 and 5 minutes; their reruns completed. Cause unknown: a point killed mid-run must be left incomplete and rerun, as anywhere.

## `param`'s queue, measured (2026-12-03, `~/cpu_test/` there)

- **One job of ours ending kills our others on its node.** 147 of our jobs ran on 7 shared nodes; 86 ended `FAILED 0:9` (their batch step `CANCELLED`, SIGKILL), and each of those 86 had another of our jobs on the same node end at most 3 s before; none of the 61 that completed was killed without one. With one job of ours a node (the 16-core wave), none died. The developer confirms it (2026-12-03): on `param` all of a user's jobs on a node are cleaned at once when one ends, a known behaviour of the site, not a fault to wait out. `hpc` does not: its waves packed our jobs on shared nodes and all completed. So on `param`, at most one job of ours a node, always. Spreading measured (2026-12-03): `-N 1-10 --ntasks-per-node=1 -c 8` got 6 nodes × 8 CPUs, and `-n 90 -c 1` 90 CPUs over the same 6 nodes as 17, 15, 2, 9, 24, 23, each at once; `sbatch --test-only` had said 4 hours for both.
- **Waits by size, every user's jobs of the last 14 days** (`sacct -a`: 67 users; `standard`, `cpu`, `hm`; array tasks left out, since they wait behind their own siblings):

  | Cores a job | Jobs (users) | Started in ≤ 1 min | Median wait | 90 % started within |
  |---|---|---|---|---|
  | 1–2 | 311 (16) | 86–97 % | 0 | 30 min |
  | 3–4 | 90 (8) | 100 % | 0 | 0 |
  | 5–8 | 409 (11) | 77–90 % | 0 | 1–33 min |
  | 9–16 | 195 (15) | 47–75 % | 0–6 min | 2.6–6 h |
  | 17–32 | 222 (13) | 31–37 % | 33–39 min | 8–37 h |
  | 48 (a node) | 363 (18) | 6–16 % | 5–9 h | 39–77 h |
  | 49–96 (two nodes) | 69 (8) | 4 % | 6 h | 38 h |

  The ranges are over two time-limit classes (≤ 1 day, longer); neither class waits reliably less.
- **One job of each size at 08:06:** 1–24 cores started in 18–19 s; 32 and 48 waited 30 min (`Priority`, `Resources`; the scheduler's estimate 4 h on) and were cancelled. `sbatch --test-only` said 38 min for every size up to 24: it does not model backfill.
- **How many at once** (98 CPUs free on 7 partly used nodes: 24, 23, 17, 15, 9, 9, 1; no node free whole; each wave asked for more than was free; 60 s of work each): 8 × 16 → 3 at once (48 cores); 14 × 8 → 10 (80); 28 × 4 → 22 (88); 52 × 2 → 46 (92); 4×16 + 6×8 + 8×4 + 12×2 submitted largest first → 22 (84). Each single size reached exactly what the gaps hold; the mix less than 2s alone, its 2s starting only once the larger had ended (one run each). The first start of a wave 15–30 s after submission: the scheduler's cycle. The user's limit, 1000 CPUs, was never near: the free gaps are the limit.

## `param`'s Spack (probed 2026-12-02, read-only)

- `module load spack` sets `SPACK_ROOT=/home/apps/spack` and loads DL-Conda 3.7; `source /home/apps/spack/share/spack/setup-env.sh` makes `spack` (a `1.0.0.dev0` snapshot, though the module says 0.20.0; arch `linux-centos7-cascadelake`).
- **A shared upstream you build on:** the site's tree is read-only, and `config:install_tree:root` is `$HOME/spack`, with the site's as `upstreams.parent-spack`. So `spack install` puts your packages in `~/spack` and reuses the site's 4725.
- **Installed there:** gcc 8.3 to 14.2, python 3.6 to 3.12 (3.11.7, 3.11.9, 3.12.1), cmake 3.30, boost 1.86, gsl 2.8, eigen 3.4, intel-tbb 2022, geant4 11.3.0, git 2.42, openssl 3.3, numpy, scipy, matplotlib 3.7. **None of Heimdall's physics packages:** no pythia8, rivet, yoda, hepmc3, lhapdf, fastjet, root.
- **Recipes known:** pythia8 8.313, rivet 4.1.0, yoda 2.1.0, hepmc3 3.3.0, lhapdf 6.5.5, fastjet 3.4.3, root 6.34.06, herwig3 7.3.0, delphes 3.5.0, madgraph5amc 3.5.6, sherpa 3.0.1.
- `spack compilers` is empty for a new user: `spack compiler find` after a `spack load gcc@13` (writes `~/.spack`).

**F6 · A third way onto `param`, natively.** Heimdall's build already has `base = "system"` with `system = false` ("they are there", `recipes/settings.toml:24`), a venv from `python` (`:23`), `setup_extra` lines in every shell and job (`machine.sh`), and packages of `kind = "external"` (`build_stack.py:96, 533`). So Spack's Python 3.11 and GCC 13, loaded in `setup_extra`, could give the base, and Heimdall builds its own stack from source against glibc 2.17; or `spack install` builds the physics packages and Heimdall takes them as `external`. No code proven either way: unverified against CentOS 7's headers and libraries (X11, OpenGL with `graphics=OFF`), and a source build of ROOT takes hours, in a Slurm job, not on the login node. It also answers F2 on `param`: Spack's Python 3.11 runs `build_stack.py`.

## The developer's rule (2026-12-02)

"We build whatever we can ourselves, and use the site's modules only as helpers" (a Python to run `build_stack.py` the first time, a compiler to start); after setup, Heimdall's own Python and stack. So a site's Spack or module is a bootstrap, never a base: F6's second and third ways (Spack's libraries as the base, Spack building the physics) are out. What stays: on `param`, Spack's Python 3.11 runs `build_stack.py` once (F2 there), then the conda base with a 2.17 floor (F1), else the image.
