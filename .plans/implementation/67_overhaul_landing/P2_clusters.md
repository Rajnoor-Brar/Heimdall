# Round 67 · P2 · `hpc`, then `param`

L4 a, L7 a, round 66's Q3 a; Q6: the old Runs there are left as they are. Each over `ssh`, each step on your word. What each holds is 00's F6 and F7, read 2026-12-22 and read again first.

### ⏸ P2a · `hpc` pulled and installed (M)

- **Acceptance:**
  - `squeue` shows none of your jobs, and `heimdall runs` there nothing live: a pull under a running job changes the code it runs.
  - The checkout's untracked items (`.plans/implementation/38_…` and `39_…`, two `landscape.py`, `test_landscape.py`, `test_shards.py`) moved to `~/Himinbjorg/forge/hpc-untracked-<date>/`, listed, each compared with git's history (five of them are there word for word, read 2026-12-22). Anything else untracked or changed: stop.
  - `main` pulled, fast-forward only.
  - **The base:** `pixi.toml` and `pixi.lock` backed up as `*.bak-<date>`; a dry solve on a copy of the two first, then `build_stack.py --base`. It may only add: the 18 wheels `[base] pypi` brings, about 80 MB from PyPI (msgspec, pyzmq, apsw, fastavro, zstandard, uvloop, pyarrow, textual and the tests' three, with what they need). A package of the base that would move: stop. That is likely, as `hpc`'s base is older than this PC's and I-233 lists two packages it may lack; then `hpc` keeps its base and runs on a venv by `env/overhaul.sh`, as it does for the drills, and `$PY3` names it in its shell block.
  - App hashes equal before and after; `heimdall doctor` clean.
  - Through Slurm, in scratch: the Demo's `jets single` ends `done`; the drill `successor` passes, and how long the successor waited is written here (I-307's real proof).
- **The way back:** the checkout at `heimdall-2-final`; the two pixi files restored, `pixi install`.
- **Check:** the commands' output, in this log.
- **Blocked by:** P1b.
- **Log:** 2026-12-22:
  - `squeue` empty. The 15 untracked files (every one word for word in git's history) and an empty `.git/index.lock` of 17 December, no git running, moved to `~/Himinbjorg/forge/hpc-untracked-2026-12-22/`. `main` pulled, `273667c9` → `7e56cd5f`, fast-forward.
  - Backed up: the two pixi files (`*.bak-2026-12-22`), and `stack/` of what is rebuilt, `apps/`, `machine.toml` (`~/Himinbjorg/forge/backups/stack-2026-12-22/`, 1.5 GB).
  - The base, solved on a copy first: only wheels added, no conda package moved; then for real, 239 packages, Python 3.12.16. So no venv is needed there. `stack doctor --quick` clean, the apps' hashes as before.
  - **The build** (Pythia 8.319, MadGraph 7, what depends on them) went in as job 194034 with `hpc`'s own releases named on the command line (FastJet 3.5.3, fjcontrib 1.105, ROOT 6.42.00, YODA 2.1.5, HDF5 2.3.0, MadAnalysis 1.11.3, Geant4 11.4.3): the recipes' defaults are older, and a plain `stack build` there would have built the older ones over them.
  - Heimdall's programs rebuilt on a compute node once Pythia was in: `App_Pythia` `f4a598b0…`, `App_PythiaCheck` `9cd3f5e4…`, `App_yd2rt` unchanged.
  - **The Demo's `jets single`** through Slurm, in scratch: `done`, 5,000 events, one 20-core job (it needs 17: `[slurm] sizes` of 8 and 2 refuse it, with the reason). Its first launch had the errand's own 1,000,000 events; stopped.
  - **The drill `successor`** passes: a Run of 491 s under four overseers of 240 s, nothing done twice, no try spent. Each successor was submitted 2 to 4 s before the one it follows ended, and waited 0, 4, 3 and 4 s, on a quiet cluster (I-307's proof; a full queue is not proven).
  - **The build ended** after 2 h: Pythia 8.319 (15 min), Delphes, MadAnalysis 1.11.3, MadGraph5 (41), MadGraph 7 (13), Whizard (38), each one's checks ok. The words that keep this machine's own versions are in `~/Himinbjorg/forge/backups/configs-2026-12-22/stack-build-words`: a plain `stack build` there would take ROOT and FastJet back. `stack doctor` on a compute node: ok 82, missing 7, failed 0. Missing are TeX and some PDF sets, `MSHT20qed_lo` among them, which were never installed there.
  - MadGraph 7: 1,000 e+e- → mu+mu- events at 91.2 GeV, 2.022 nb; this PC gave 2.02.
  - The checkout is at `37590d0c`.

### ⏸ P2b · `hpc`'s work dirs (S)

- **Acceptance:**
  - Which of the two registered work dirs, on your word; the study's has 32 uncommitted changes, committed there first by path, if you say so (Q2's rule).
  - P1a and P1b for its errand files: 22 in the study's, none in the demo's. Its 16 and 6 old Runs are not touched.
  - `machine.toml` and each `heimdall.toml` there read by the new tree with no key refused; a key that is, is shown to you, not changed.
  - The sync tried once each way with this PC, with a new Run of the Demo (A3 ends here for `hpc`).
  - The drills' worktree `~/Github/Heimdall-3` removed (`git worktree remove`), and `venv3` unless P2a kept it.
- **Check:** as P1.
- **Blocked by:** P2a.
- **Log:**
  2026-12-23, on the developer's word:
  - 17 PDF sets the study's configurations name copied from this PC (1.4 GB, checksums equal, each one loads); 6 more that this PC has and no configuration names were not.
  - The sync key had no restriction in this PC's `authorized_keys`, against `slurm.md`. Locked now: `restrict,from=…,command="rrsync -wo <Himinbjorg>/inbox"`, and `hpc`'s `[clients.lab] inbox = "."`. A command and a read are refused from `hpc`; a Demo Run's sync arrived. The files before: `authorized_keys.bak-2026-12-23` here, `machine.toml.before-inbox` in `hpc`'s `backups/configs-2026-12-22/`.
  2026-12-23, `hpc`. The developer: the study's work dir only; the demo's is left as it is.
  - **Its errand files** were word for word what this PC last sent, so this PC's converted ones went over by `heimdall site send`, nothing lost; nothing committed there. A copy of the old ones: `~/Himinbjorg/forge/backups/configs-2026-12-22/workdir.tgz`. Its 16 old Runs, and the demo's 6, are not touched; `heimdall runs` names the converter for them.
  - Checked one by one, 38 files: the verdicts are this PC's. 18 do not load, each for a reason of its own that is the developer's to settle; one more is refused only once planned (a value its quantity does not define). The largest, 60 configurations and 15,556 points, loads, and took an hour and 10 GB to plan (I-324).
  - No key of `machine.toml` or `heimdall.toml` is refused.
  - **The sync:** a new Demo Run, sent and launched from this PC (`site send`, `site do hpc -- run`), ran there, came back into the inbox by itself and was taken in by `retrieve`: `done`, plots with it.
  - The drills' worktree and `venv3` removed; the reports kept in `~/Himinbjorg/forge/backups/drills-66/`.

### ⏸ P2c · `param` (M)

- **Acceptance:**
  - `squeue` empty; the checkout pulled, fast-forward only. The image is not rebuilt, so its apps stay.
  - The image's venv is there since round 66 (`~/Himinbjorg/venv-image`) and `heimdall` finds it by itself; its list compared with `[base] pypi`. A wheel that is missing comes by `hpc`, since PyPI does not answer from `param`: named, with its size, before it is fetched.
  - Hashes of the image's apps equal before and after; the Demo's `jets single` through Slurm, from the image, ends `done`.
  - Its registered work dir as P2b: 20 errand files, its 2 old Runs left. The demo beside it, not registered: on your word.
  - The sync tried once; the drills' clone `~/Github/Heimdall-3` looked at, then removed (a clone, as git 1.8 has no worktrees).
  - `shards` there stays waived; tried again only if three nodes have room: `SHIM=~/bin/heimdall tests/drills/run.sh param shards --spread --wait 7200`.
- **The way back:** the checkout at `heimdall-2-final`; the old tree does not read the venv.
- **Check:** as P2a.
- **Blocked by:** P2b.
- **Log:**
  2026-12-22/23, `param`. The developer's later word: a new image, with Pythia 8.319, Rivet 4.1.5 and MadGraph 7.
  - `squeue` empty; pulled, `f9bad7b` → `7e56cd5`; the shim and `machine.toml` copied to `~/Himinbjorg/forge/backups/configs-2026-12-22/`; the study's errand files sent as on `hpc`; the drills' clone removed after a look (clean, in `main`), its report kept.
  - **The image** took six tries, each stopped by its own checks: no `rsync` for Pythia's `make install`; conda-forge's ROOT brings Pythia 8.312 into the base, and 8.319's `main164`, Python module and data each found the other's. Fixed in the recipe, the engine and `rules.mk` (`toolkits.md`).
  - 2026-12-23, the image built, 13 packages checked, 4.98 GB, at `37590d0c`; the doctor: ok 65, missing 10 (no TeX; three FastJet contribs, which the old image lacks too), failed 0. The apps, Whizard and the Python module use 8.319.
  - Copied to `param` beside the old one, checksums equal; the checkout pulled to `37590d0`. Through a trial shim in a scratch folder, the Demo's 5,000 events and its merge ended within a minute through Slurm.
  - That Run ended `done`, with its plots. Its sync did not arrive: this PC has no login by `param`'s key on record since 2026-12-10. Twice, right after `param`'s login node tried to log in here, `param` stopped answering this PC on every port (about six hours the first time), while `hpc` reached it: do not try that way again. The developer: `[slurm] sync` off there; `retrieve param` fetches from here.
  - `param-via-hpc`, the second way `machine.toml` names, is in no `~/.ssh/config` here.
  - **Left there, on the developer's word** ("Dont bother with param", 2026-12-23): the shim still runs the old image, `sync = ["lab"]` is still in its `machine.toml`, and its checkout is from before 67.1. The new image lies beside the old one, tried and ready. To take it up: `git pull`, point the shim at the new image, `sync = []`, `heimdall build` in the work dir. P2c blocks nothing.
