# Round 66 · P14 · The image on `param` (Q1 a)

L7 a and V583. Read 2026-12-21 (00 F3): `param`'s `~/bin/heimdall` runs `~/images/lab.sif` with `~/Github/Heimdall` bound over the image's Heimdall (`--dev`), Slurm 20.11.8 on its login. Names are 00 § How a step is done's.

### P14a · The relay and the venv (M)

- **Acceptance:**
  - Inside an image (`HIMINBJORG_IMAGE` set, today's test), the staff's Slurm commands (`sbatch`, `sacct`, `scancel`, `squeue`, `sinfo`) go through today's relay (V583: the shim's six commands relayed to the host), not called directly; `[slurm] image` is no longer refused (V668 retired), and the foreman and overseer scripts start inside the image as today's job scripts do.
  - `env/overhaul.sh --image` (or its successor after P12d) makes the venv over the image's Python, on the host's disk (`<Himinbjorg>/venv-image/`), and the shim puts it on the image's path at run time (L7 a); the image is not rebuilt, so its apps and its points' identities stay.
  - On `param`, read only: its Slurm 20.11's answers to the staff's `sacct --format`, `--signal=B:USR1@`, `--dependency=singleton` and `afterany` read from its man pages or `--help`; a difference is fixed in `slurm.py` with a test, or blocks P7d3.
- **Check:** `$T tests/core/execution/test_slurm_image.py`; the relay's argv equal to today's (its old tests' cases).
- **Files:** `framework/core/execution/slurm.py`, `core/offices/site.py`, `recipes/platforms/container/shim.sh`, `env/overhaul.sh`, tests.
- **Seam:** the relay, with the emulated Slurm.
- **Blocked by:** P12d.
- **Log:**
  - 2026-12-22: read-only availability check while P1's local gates run: `param` answers with unchanged known host key, Slurm **20.11.8**; `sbatch --help` advertises `--dependency=type:jobid[:time]` and `--signal=[[R][B]:]num[@time]`. No remote files, venvs, image, checkout or jobs changed. Exact sacct columns and afterany/singleton manual check follows; relay implementation still waits for P12d.
  - 2026-12-22: remaining read-only compatibility checks succeed: `sacct --helpformat` lists `ExitCode`, `Reason`, `State`; its help supports `-X`/`--allocations`. `man sbatch` documents `afterany` after predecessor termination and `singleton` after earlier same-name/user jobs terminate. These interfaces match the current staff's requirements; an actual image launch remains unproven until P14b/P7d3.
  - 2026-12-22 `48efb581`: every Slurm command of the staff, the launch's look for a live Run and `runs --stop --force`'s `scancel` go by `paths.host_run` (the relay, inside an image). A launch made inside an image writes scripts that start the overseer and the foremen by the shim, and source nothing of the host's. `env/overhaul.sh` inside an image makes `<Himinbjorg>/venv-image`; `heimdall` takes it by itself while the image's base lacks the packages. Check: `test_slurm_image.py` with `test_image_run.py` and `test_cluster.py`, 35 passed; all of `tests/core/execution`, 301 passed.
  - `[slurm] image` is **not** simply accepted, as this step says it would be: see Implementation_Notes.

### P14b · A run inside an image, emulated (S)

- **Acceptance:** with the emulated Slurm and an image stand-in (today's tests' way of faking `HIMINBJORG_IMAGE` and the relay), the Demo's `jets single` launched as `param` would launch it ends `done`, its products equal to a direct run's.
- **Check:** `$T -m slow tests/integration/test_slurm_image_emulated.py`.
- **Files:** the test.
- **Blocked by:** P14a.
- **Log:**
  - 2026-12-22 `6527e402`: the Demo launched by the shim from a stand-in image on the emulated Slurm ends `done`; every job starts by the shim; identities, seeds and products equal a direct run's. 1 passed, 45 s.
