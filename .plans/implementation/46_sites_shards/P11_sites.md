# P11 · Sites from the lab PC (design 19 P4)

The design is [19 P4](../../design_plans/19_cluster/P4_sites.md): `[sites]`, connecting, the twin, sending, running and watching, retrieving, unifying. D1–D3, D7, D17, D20; gate 2 items 1–3. `site update` is not built (gate 3 item 6).

**P11.1 Sites and connecting** (M).
- `[sites.<site>]` in machine.toml (`ssh` profiles, `with`, `route`, `heimdall`, `himinbjorg`) and in heimdall.toml (`work`).
- Profiles tried in order, the one that answered kept in `$HIMINBJORG/sites/<site>.toml`.
- The master (`ControlMaster=auto`, `ControlPersist=10m`, the first connection without `BatchMode` when a terminal is there).
- The twin's heimdall.toml must name this work dir.
- `heimdall utils sites` tries each profile and says which answer and how fast; `--via`.
- Check: `python -m pytest -q tests/runner/test_sites.py -k connect` (a fake `ssh` of the real `CompletedProcess` type, the "site" in `forge/scratch/`).

**P11.2 The twin and sending** (M).
- `heimdall site init <site>`.
- rsync of `configs/`, `modules/`, `tools/` and `heimdall.toml`.
- The manifest `<twin>/.heimdall/sent.toml`: an edit made on the twin refuses a send (`--overwrite`); a send from a second client is allowed and said.
- Check: `python -m pytest -q tests/runner/test_sites.py -k "init or send"`.

**P11.3 Running and watching** (M).
- `run --on <site> [--with slurm]` sends, then runs on the twin over the master.
- The client's registry entry is of kind `site`.
- `runs` makes one batched call a site (`heimdall runs --json`). `status`, `log`, `-w`, `-s` and `--pause` run the twin's own commands with a terminal.
- Revisions are compared at each send, and a difference is said.
- A dropped master during `-w` ends with the reconnect command (19 P4's "not yet specified", decided here).
- Check: `python -m pytest -q tests/runner/test_sites.py -k "run or views"`.

**P11.4 `retrieve` and `unify`** (M).
- `heimdall retrieve <site> [A[/E[/R]]] [--library] [--logs]` copies into `sites/<site>/`, `--copy-unsafe-links` unless `--library` (X5), with `sync.toml` and the size first. It takes a pushed Run from the lab PC's inbox when its `sync.toml` is newer than the twin's last answer (19 P5 § Reading on the client), and says when the site's revision differs from the client's.
- `hpc:A/E/R` is read in place.
- `heimdall unify <site> A/E/R [--as A/E/R]`, with its refusals, `unified_from`, and marks and labels rewritten.
- Datasets outside a work dir (19 P4's "not yet specified"): named in heimdall.toml and sent. The developer's work dirs' datasets are read to choose, never named.
- Check: `python -m pytest -q tests/runner/test_sites.py -k "retrieve or unify or inbox"`.

**P11.5 The milestone** (S). From the lab PC: 07's closed-when on `hpc`:
1. `run --on hpc --with slurm` of the Demo;
2. `runs`;
3. `retrieve`;
4. `plot hpc:Demo/jets/01`;
5. `unify`.

Then once with the Tailscale profile only, if `hpc` is reachable that way from the lab PC (it is not reached the other way, 19 P5). If it is not reachable, write it in Progress.
- `[sites.hpc]` goes into the lab PC's `machine.toml`, backed up first.
- The demo work dir is a new scratch work dir on the lab PC (`forge/scratch/sites-demo/`), never a real study's.

Blocked by: P10 (P10.2's failure does not block). Log:
- 2026-12-06: P11.1–P11.4 built: `[sites]` (both files), `site.connect` (profiles in order, the kept one first, the master, the twin's name checked), `heimdall utils sites`, `heimdall site init|send|do`, the manifest `.heimdall/sent.toml`, `run --on` with its `site` entry and `site.refresh` in `runs`, `retrieve` (the inbox first), `<site>:A/E/R` read in place, `unify`. Checks: `tests/runner/test_sites.py` (14: connect, init, send, run, views, retrieve, unify, inbox), `test_complete`, `test_groups`, `test_paths`, `test_runs`, `test_live`, `test_docs`, `test_sizes`, `test_imports`.
- 2026-12-06 23:40: **P11.5's milestone holds.** The `run --on hpc --with slurm` of `single` (178800 → finish 178801) ran there: `heimdall runs` here shows its entry `done · 1/1`; `heimdall retrieve hpc` fetched `03_single` into `sites/hpc/` (0.01 GB; it says hpc's Heimdall is at `fa1fcdc`, this one at `3a689de`); `heimdall plot hpc:Demo/jets/03_single` drew 51 of 51 pages in place; `heimdall unify hpc Demo/jets/03_single` made it `Demo/jets/01_single` here, saying its points keep the site's identities.
