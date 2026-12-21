# Round 65 · P10e · The switch

Design 07 P10e. After it, `heimdall` on this checkout's branch is the new tree; `main` is unchanged until round 66's merge.

### P10e1 · The move (M)

- **Acceptance:**
  - `main` merged in first; `test_copies` green (nothing left to port).
  - In one commit, by `git mv`: `framework/runner/` deleted but `__init__.py`, `errors.py`, `formats.py` and `results.py`, each re-exporting its new module (L1 a, L2 a, A27); the rest of `framework/` replaced by `framework3/`'s tree (`core/`, `painter/`, `plots/`, `stats/`, `documents/`, `reports/`, `schemas/`, `standard/`, `make/`, `utilities/`), `framework3/` gone; `bin/rt2yd` byte for byte (`git diff` empty for it); `framework/work.mk` one line (A29); `heimdallkit.py` in place.
  - `tests3/` moved into `tests/` along the tree (`tests/core/<package>/`, `tests/painter/` …); the old test files the ledger calls `ported` or `carried` or `retired` removed from their old places; `tests/integration/`, `tests/cxx/`, `tests/fixtures/`, `tests/reference/`, `tests/golden/` kept; `tests/conftest.py` the union of both roots' fixtures.
  - `COPIED.toml` and `test_copies` read `main`'s blobs (A26).
  - Paths outside `framework/` (F5): `Makefile` (`schema`, `colormaps`, `docs` targets on the new modules, `check` on `tests/test_isolation.py`), `launch.sh` (`core/offices/shell.py`), `pyproject.toml` (import-linter's roots, pytest's paths), `env/heimdall3` removed (`heimdall` is the new tree), `bin/heimdall` on `venv3` (Q2 a).
  - `parallelism` refused (round 63's L2 a): an errand or `-D` naming it is an error naming `[local] workers` and `[slurm]`'s sizes.
  - The stable pages' `code:` lists rewritten to the new paths by a script kept in `forge/rewrites/code_lists.py` (Q3 a), the prose untouched; `test_the_rank_table_is_the_runners` retired in the ledger for `lint-imports`' contracts (F4).
  - Generated docs regenerated (`make docs`, `make schema`): `docs/MAP.md`, `docs/reference/`, `run.schema.json`.
- **Check:** `PYTHONPATH=framework ~/Himinbjorg/venv3/bin/lint-imports`; `$T3 tests/golden tests/test_ledger.py tests/test_copies.py`; `heimdall help` lists the inventory's commands.
- **Files:** the whole tree.
- **Seam:** golden; the ledger.
- **Blocked by:** P10d5, Q1–Q4.
- **Log:** Done 2026-12-22, `1bdfed1b`, after main merge `70d9f624` and pre-move copies 4 passed. Transport by git mv; only runner errors/formats/results aliases remain. Docs/schema regenerated. Canonical focus (goldens, ledger, copies, isolation, docs, sizing/parallel/spares/layers, offices, inventory, catalogue and DDL): **1610 passed, 3 skipped, 28.44s** (`/tmp/heimdall-round65-switch-focus3.log`, scratch `e1g3`); import contracts 3 kept/0 broken; production Ruff and diff check clean. 197 protected fixture/reference/golden/C++ files, rt2yd, heimdallkit and original formats bytes unchanged; moved plans fixture identical. 85 stable code lists rewritten, prose byte-identical. Failed focus states `e1green` (15 failed/1429 passed) and `e1g2` (3 failed/1445 passed) retained; causes and decisions in Implementation_Notes. No live workload remains. Final complete suites pending P10e2.

### P10e2 · The suites green (M)

- **Acceptance:**
  - `$T3 -m "not slow"` passes, alone; then `$T3 -m slow`, alone; `pgrep -af forge/scratch` empty after each.
  - The Demo end to end through `heimdall run` (not `env/heimdall3`): `done`, its pages equal to `main`'s (round 64's P10s check).
  - `heimdall docs --drift > forge/scratch/drift-65.txt` and its list copied into round 66's plan (P12b's input).
  - `main`'s failing tests are not carried here: `main` is green since round 64's P0d, or each failure is named.
- **Check:** the two suites; the drift list.
- **Files:** fixes only, each its own commit.
- **Seam:** the suites.
- **Blocked by:** P10e1.
- **Log:** In progress through test fix `ef532d2a` and copy marker `71357135`. Full fast at 35351975 passed **5670/6 skipped, 2167.00s**; full slow at that commit found only one retired generator-summary assertion (**160 passed, 1 failed, 1567.97s**). The real named generator case now passes with stronger four-page/three-curve/PDF/PNG checks (**1 passed/79.59s**). Copies 4 passed/0.52s, Ruff clean, guard zero. Repeat complete fast then slow at the final checkpoint; no exceptions. Drift must be rechecked there; report remains pending.
