# P12 · The image, and `param` (design 19 P3)

X8's pause here was removed by the developer (2026-12-06).

The design is [19 P3](../../design_plans/19_cluster/P3_image_param.md), steps 1 and 3–10 (step 2, the rename, was P1.3). Gate 2 item 4: downloads (b) before (c), each named in Progress before it runs.

**P12.1 The 2.17 floor tried** (S, download (b): pixi's static binary, about 25 MB, and conda-forge's repodata, about 100 MB, on `param`).
- `base_glibc` (default: the host's `ldd --version`) is written into the base's manifest as `system-requirements`.
- A pixi solve on `param`'s login node, nothing installed.
- If it solves: `param` is a native site through round 38's bootstrap, with Spack's Python as the helper (19 P3), and P12.6's image is still built (it is the only stack of the lab PC's own binaries). If it does not, the solve's error goes in Progress, and the image is the route.
- Check: `python -m pytest -q tests/runner/test_bootstrap.py -k glibc`; the solve's output in Progress.

**P12.2 Roots apart, binds** (M), steps 3 and 4:
- the program root from `HIMINBJORG_IMAGE`, else `HIMINBJORG`; the state root always `HIMINBJORG`;
- binds by one rule, `--cleanenv`.
- Check: `python -m pytest -q tests/runner/test_roots.py tests/runner/test_image.py` (a read-only fake image root; every write lands in the scratch state root).

**P12.3 The shim** (S, step 5): `apptainer run x.sif --install-shim ~/bin`.
- Check: `python -m pytest -q tests/runner/test_image.py -k shim`.

**P12.4 Planning inside, Slurm outside** (M, step 6; I-86, C2).
- `submit.sh` is written inside the image and run by the shim on the host.
- `squeue`, `sacct` and `scancel` run on the host.
- D9's refusal is lifted for an image.
- Check: `python -m pytest -q tests/runner/test_image.py -k submit tests/integration/test_cluster_emulated.py`.

**P12.5 User code, PDF sets, F3** (S, steps 7–9): `<work>/build/<image revision>/`; `pdf_sets` plus a bound `LHAPDF_DATA_PATH` folder; the image's revision in a record.
- Check: `python -m pytest -q tests/runner/test_image.py -k "build or pdf or revision"`.

**The stack on `param`** (the developer, 2026-12-05: "Install all the current stack"): the lab PC's whole stack (`heimdall u-env stack status` there: the core, the extra group, HepMC2, QD, BlackHat, OpenLoops, Collier, Recola, OpenMPI, QCDLoop, MadGraph, MadAnalysis5, WHIZARD, ONNX Runtime, Geant4 with its data), natively (P12.1's answer) or in the image's recipe. Its downloads are named with sizes in Progress first.

**P12.0 The lab PC's stack on `hpc`** (M, a Slurm build job; the developer, 2026-12-05: "schedule hpc with param as well"). `hpc` lacks 14 of the lab PC's packages. A dry run there at `751b3ec` (`build_stack.py packages="…" --dry-run --resume`) planned exactly these and nothing already built:
- HepMC2 2.06.11, HDF5 2.3.0, OpenMPI 5.0.11;
- QD 2.3.24, BlackHat 0.9.9, OpenLoops 2.1.5 (with its process libraries, about 30 MB), Collier 1.2.10, Recola 1.5.1;
- QCDLoop 1.9.0, MadGraph 3.8.1, MadAnalysis5 1.11.3, WHIZARD 3.2.0;
- ONNX Runtime 1.29.0, Geant4 11.4.3 (with about 2.2 GB of data).

The tarballs come to about 250 MB, the whole about 2.4 GB, each from its project's release site.

1. The same-version tarballs (all but HDF5, MadAnalysis5, WHIZARD and Geant4) are rsynced from the lab PC's `forge/downloads/` into `hpc`'s, so only the rest are fetched.
2. `machine.toml` is backed up, and the packages added.
3. `bifrost -b <the 14>` on the login node submits one build job: 8 CPUs, `--exclude=n76`, no `--mem`.
4. `hpc`'s rc block is not touched.

Run it before or beside P12.6, so both sites get their stacks in one stretch. The downloads are named here and in Progress before they run. They are this round's to make: the developer ordered the stack on 2026-12-05.
- Check: `heimdall u-env stack status` on `hpc` lists every package as built, and `heimdall u-env stack doctor` is clean; the job's log is in Progress.

**P12.6 The image built and `param`** (L, download (c): Ubuntu 24.04 from Docker Hub and the stack's packages, a few GB, named with its size in Progress first; I-85).
1. Built on the lab PC, detached and light (`setsid nohup taskset -c 0-5 nice -n 10 …`).
2. Copied to `param`.
3. `heimdall run --with slurm --probe` through the shim (or natively, by P12.1).
4. The Demo `--with slurm` on `param` (`spread = true`, 19 P2), with one job re-planned and agreeing with the plan (no `changed`).

- Check: the probe's table and the Demo's outcome in Progress; `squeue -u $USER` on `param` empty at the end.

Blocked by: P11. Log:
- 2026-12-06: P12.1 done. `base_glibc` (recipes/settings.toml) writes `[system-requirements] libc = { family = "glibc", version = … }` into base/pixi.toml on Linux; unset, nothing (pixi's 2.28, as before). On `param` (login04, glibc 2.17): pixi 0.85.0 copied from the lab PC's `forge/downloads/`, the lab PC's base manifest (`build_stack.py --dry-run base_glibc=2.17`, the core and `packages=all`) locked in `~/heimdall-p12/` with `pixi lock`, nothing installed: both solve (rc 0), sysroot_linux-64 2.17-h0157908_18, every `__glibc` bound `>=2.17` (153 of them). So `param` can be a native site through round 38's bootstrap; P12.6's image is built still (19 P3). Check: `tests/runner/test_stack_build.py -k glibc`.
- 2026-12-06: P12.2 `5538676` (`paths.program_root`, the loaders; `test_roots.py`). P12.3–P12.4 `e0571eb`: the shim and its relay (V583); every Slurm call by `paths.host_run`; a job in an image execs the shim; `test_image.py`'s shim tests run a submission through a fake runtime that has no Slurm inside, so `sbatch` reaches the host's stub only by the relay. P12.5 `d6a9bc8` (V584; PDF sets; the revision). The build binds the lab PC's downloads `5795c31`. Checks: `tests/runner/test_roots.py tests/runner/test_image.py` 17 passed; the Slurm, sites, sync, views and emulated-cluster tests 346 passed.
- 2026-12-07: P12.6 step 1 done: `~/Himinbjorg/images/lab.sif`, 4.06 GB, `heimdall.revision 1a4ff54d8e4c`, built at the fifth try (log `forge/logs/image-lab.log`; tries 4 and 5's before it kept as `image-lab.4.log`, `image-lab.5.log`). What each try met, each fixed with its test: whizard 3.2.0 behind hepforge's bot check (`7c56ddd`, 3.1.8 from the cache); OpenMPI's two-rank check refusing root under `--fakeroot`, twice (`31549ec` in `%post`, then `2e09b53` through `build_stack.py`'s clean environment); MadGraph's OneLOop running a bare `ar`, which the base lacked (`1a4ff54`, binutils in `[base.tools]`). Check: in the image (unpacked: the lab PC has no squashfuse, so `APPTAINER_TMPDIR` on disk, `/tmp` being 7.5 GB) Sherpa, mg5_aMC, whizard, rivet-config, root-config, Herwig and ar are found, scipy 1.18.1 imports, `heimdall --help` answers.
- 2026-12-07: P12.6 steps 2–3 done. `lab.sif` rsynced to `param:~/images/` (4,063,895,552 bytes, as on the lab PC); `apptainer run lab.sif --install-shim ~/bin`. The shim stopped at once under param's bash 4.2 (`more[@]: unbound variable`): fixed `b35b6da`, the installed shim patched the same way by hand (`~/bin/heimdall.orig` kept; the next image carries it). `heimdall utils build` in `~/heimdall-demo`: 1 module program and 1 Rivet plugin in 25 s, into `build-images/1a4ff54d8e4c/`, the host's `build/` empty (V584). `heimdall run --with slurm --probe`: job 646829 on cn002, every row `same` or `differs, by design` but `$TMPDIR`'s file system (xfs on login04, tmpfs on the node); heimdall, App_Pythia, App_PythiaCheck and App_yd2rt by the same sha256; conda-forge and PyPI reached; clock −0.8 s. Slurm by the relay throughout (V583).
- 2026-12-07: P12.6 step 4 submitted. The first try was refused, `no worker fits`: jets' points take 12 CPUs and `standard`'s gaps were 4–7 CPUs on 5 `mix` nodes (the site's state, not a fault). param's machine.toml `[slurm]` now `spread`, `sizes = [48, 4]`, `cores = 192` (the developer's choice, 2026-12-07; backup `machine.toml.bak-20261207`), the Demo's own `spread`/`cores` dropped. `heimdall run Demo/jets --with slurm -D 'slurm.time="03:00:00"'`: workers 646831–646834 on cn036 (8), cn081 (7), cn002 (5), cn030 (4), finish 646835.
- 2026-12-07: P12.0 submitted. Main pushed (`fa1fcdc..df5f579`, the developer's order); `git pull --ff-only` on hpc, no app source changed. hpc's base is conda already with the core ready-made, so the build is 10 packages: hepmc2, qd, blackhat, collier, recola, openmpi, madanalysis5, qcdloop, madgraph, whizard 3.1.8 (hepforge's bot check, as for the image); their tarballs rsynced from the lab PC's cache. `heimdall u-env stack build "packages=@lab-conda …" cores=8 root_cores=2 whizard.release=3.1.8 …` from the login node: job 179209, 8 CPUs, 23:00:00, `day` (by `[slurm] partitions`), log `~/Himinbjorg/forge/logs/build-179209.log`.
- 2026-12-07: P12.6 done. The Demo's jets on `param` through the image: the four workers COMPLETED in 7:21–7:48 on cn036, cn081, cn002 and cn030 (8, 7, 5 and 4 CPUs, under the points' 12 threads: the same identities), the finish job in 0:36; 4 of 4 points complete. Re-planned (`heimdall run Demo/jets --plan`): no `changed`, each point `complete; library …, first by Demo/jets/01_pdf`. `squeue -u $USER` on `param` empty.
- 2026-12-07: P12.0's first job 179209 FAILED at once: `the stack … is C++17; a C++20 build would mix ABIs`. It had been given the image's `@lab-conda` set, which is C++20; hpc's stack, like the lab PC's, is built from source at C++17. Resubmitted with the lab PC's own set, `packages="all hepmc2 qd blackhat openloops collier recola openmpi madanalysis5"`, C++17 (dry run: 13 to build, the plan's 14 less OpenLoops, built since): job 179214, log `build-179214.log`. ONNX Runtime's tarball rsynced from the lab PC's cache too; HDF5 2.3.0, Geant4 11.4.3 (and its data) and MadAnalysis5's are fetched by the job, as named above.
- 2026-12-07: P12.0's job 179214 FAILED at 8/13, MadAnalysis5: `ModuleNotFoundError: No module named 'six'` (its `madanalysis/enumeration/ma5_running_type.py`). hepmc2, hdf5 2.3.0, qd, blackhat, collier, recola and openmpi (1h 08min, its two-rank check ok) built before it. hpc's base has no `six`; the lab PC's and the image's had it through another package. Fixed `9e755e3` (`base = ["six"]` in madanalysis5's recipe, with its test). hpc's checkout is at `df5f579` and is changed only by a pull, so the build is resubmitted with `base_packages=six` on its command line: job 179258, log `build-179258.log`; the seven built are kept (`--resume`).
