# Round 38: implementation issues

Each finding left open: its output, and what it blocks.

- **2026-12-02, at P3.1: `tests/runner/test_palettes.py` fails at `e9c756a` with this round's changes stashed** (4 failed, 11 passed): `framework/plot/palettes.toml`'s `distinct` and `rainbow` lists no longer meet the test's contrast and delta bounds (`min contrast 1.29 >= 2.25`, `least_delta 22.4 >= 30.7`, rainbow `1.47 >= 1.95`), and `test_every_palette_is_colours_and_distinct_is_the_default` sees 4 more colours than it expects (first extra `#00FFBF`). Outside this round (no palette is touched here); it blocks nothing of round 38, but the fast suite at the pause will count these 4.
- **2026-12-02, at the pause: two more tests fail at `0a578c0` with this round's changes stashed, by the same palettes:** `test_mpl_drawing.py::test_twelve_curves_take_distincts_twelve_colours_and_a_thirteenth_is_said` (an extra colour `#0fffff` beyond `distinct`'s) and `test_plot.py::test_mpl_cycles_mkhtmls_line_styles_when_the_palette_wraps` (the line style changes at index 5, not after the palette's length). With the 4 of `test_palettes.py`, these are the fast suite's 6 failures; none touches the cluster.
- **2026-12-02, P6.2: a node's clock is ahead of the login node's on `hpc`:** +61.5 s on n38 (the probe's clock row, ± 5 s), at least +4.6 s on n87. Anything that compares a file's mtime written on a node with a time taken on the login node (`--rerun-since`, a resumed `--rerun`; the registry's ages) may be off by a minute there. Design 19's P2 to weigh; the site's admins may fix NTP.
- **2026-12-02, P6.2: `heimdall run` on `hpc`'s login node does not lock against jobs** (V516): the login node is the NFS server, and its `flock` never meets the nodes'. Two jobs lock each other. A user running points by hand on the login node while a submission runs the same points could write one point twice. Design 19's P2 to weigh (refuse a run on the login node beside a live submission of the same Run, or say it).
- **2026-12-02, the pause: a second pytest session ran beside the slow suite**, the probe's 9 tests with their own `--basetemp`. The conftest's session fixtures still ran `make all` in the shared `forge/scratch/work` and each test cleared the shared `forge/scratch/runs`, so a slow test reading the registry then could have failed spuriously. The slow suite's count is taken from a rerun alone if it fails.

## P6.3: the first build job failed on a download cut mid-stream

Job 173438 (n75, 8 CPUs) ended FAILED 1:0 after 01:19:22, in the base's `pixi install`:
`failed to fetch libboost-headers-1.92.0-h707e725_5.conda … stream error received: unexpected internal error encountered`.
A transient break in conda-forge's response, not a refused host (the probe reached conda-forge from a node). The same
script was resubmitted as job 173686; the build resumes by its stamps. If it recurs, the base's fetch wants a retry.

## P6.3: the second build job built on 1 core and stopped at FastJet's patch

Job 173686 (n91, 8 CPUs) ended FAILED after 01:36:41: the base (215 packages, 45 min), lhapdf, pdfsets and
hepmc3 built and checked; then `patch` of `fastjet-3.5.0-siscone-thread-local-ranlux.patch` on FastJet 3.5.3
failed two hunks (3.5.3 marks `eta_min`/`eta_max` `SISCONE_WINDLL`). Fixed in 04ed987 (a 3.5.3 patch).
Its log said `C++17 -O2, 1 cores (ROOT 1)`: `idle_cpus` took the node's load from the job's 8. Fixed in eca6f08
(V517). Resubmitted as job 173996.

## P6.3: the third build job stopped at ROOT 6.42's configure: no CFITSIO

Job 173996 (n38, 8 cores now) ended FAILED after 00:55:24: FastJet 3.5.3 (its new patch applied) and fjcontrib
built and checked; ROOT 6.42.00's cmake: `The required package CFITSIO was not found` (6.42 dropped that builtin
fallback too). Fixed in 5f6c3a9 (cfitsio in the base, apt, Homebrew). Resubmitted as job 174179. The packages built
before it read `changed` in `stack status` (the base's list is in their digest); none rebuilds for it.

## P6.3: the fourth build job stopped in ROOT's builtin xrootd: a node's systemd

Job 174179 (n38) ended FAILED after 01:22:02, ROOT 6.42 configured (CFITSIO found) and building: its builtin xrootd,
configured with none of ROOT's settings, found n38's `/usr/include/systemd` and `/usr/lib64/libsystemd.so`, then
`systemd/sd-daemon.h: No such file` under conda's compiler. The base's ROOT now tells it not to look for systemd.

## P6.3: the fifth build job landed on n76, which has no outside network

Job 174379 (n76) ended FAILED after 01:06:48 (about an hour of it the old trees removed and ROOT's source unpacked
on NFS), in ROOT's configure: `Checking internet connectivity - failed` (one 10 s fetch of root.cern), then
`clad` and `builtin_vdt` switched off silently, then a stop at `builtin_xrootd` and `builtin_rendercore`.
`ssh n76` from the login node: `getent hosts root.cern` empty, curl 000 after 12 s; n38, n75, n87, n91 resolve it
and fetch root.cern and conda-forge in about 1 s (2026-12-03). A node of `day` with no DNS: the probe checks
one node, so it cannot see this. Resubmitted as job 174819 with `--exclude=n76`.
Two findings for later, not this round's: (1) ROOT's configure on a node without network turns builtins off
silently where it can, so a build there could finish with less than the recipe asks: the recipe could pass
`-Dfail-on-missing=ON`; (2) `bootstrap.sh --slurm` has no `--exclude`.

## P6.3: the sixth build job: ROOT 6.42 and YODA built; Rivet's checks found no libHepMC3.so.4

Job 174819 (n89; n76 excluded) ended FAILED after 05:01:51: ROOT 6.42.00 built and checked in 3 h 14 min (version,
features, import ROOT, fill and fit), YODA 2.1.5 in 15 min; Rivet 4.1.5 built, then `import rivet`:
`libHepMC3.so.4: cannot open shared object file`. HepMC3 installed into `stack/hepmc3/lib64/` (CMake on a RHEL-like
OS); the build's environment had `lib/` only, though `env/heimdall_env.sh` has both. Fixed; resubmitted.
n89 has 16 CPUs and 13 GB: 8 ROOT compilers fitted, with no headroom to spare.

## P6.3: the seventh build job: Rivet built; Pythia 8 built without HepMC3 (lib64 again)

Job 175406 (n89) ended FAILED after 01:54:12: Rivet 4.1.5 built and checked (1 h 40 min); Pythia 8318's configure:
`Disabling HEPMC3 - library HepMC3 missing` (it looks in hepmc3/lib). The build's library path was a partial
fix: every CMake install now goes into lib/. Resubmitted with `--rebuild hepmc3`, which rebuilds what needs it.

## P6.3: the eighth build job completed: HepMC3 in lib/, Rivet and Pythia 8 checked; ThePEG, Herwig, Delphes left

Job 175435 (n89) COMPLETED in 01:56:51: HepMC3 into lib/, Rivet 4.1.5 (1 h 40 min) and Pythia 8318 (HepMC3 now
in it) built and checked. `--rebuild hepmc3` builds only it and what needs it: ThePEG, Herwig and Delphes were
never reached. The stale `stack/hepmc3/lib64/` (its 6 files all in lib/ anew) removed, since the shell puts lib64
first. The last build, no arguments, is job 175460.
The build ended by writing its `# >>> Heimdall >>>` block (the `gjallarhorn` and `bifrost` functions) into hpc's
`~/.bashrc` and `~/.zshrc` (shell_rc's default): not asked before. Left for the developer's word.

## P6.4: Rivet's flags named the stale hepmc3/lib64

`heimdall utils build` in the Demo work dir: `cannot find -lHepMC3` linking Rivet_photo_eic.so. Rivet was rebuilt
(job 175435) while the old `stack/hepmc3/lib64/` still stood beside the new lib/, and its configure took lib64:
`rivet-config`, `rivet-build`, `rivet.pc`, `libRivet.la` name it. The order was mine (lib64 removed after, not
before). A finding for later: a rebuild installs over the old install folder without clearing it, so a stale file
of the old install can be found by what builds next. `--rebuild rivet` submitted.
