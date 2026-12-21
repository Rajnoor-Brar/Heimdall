# Round 66 · P12 · Migration, docs, the base

Design 07 P12, design 02 § Old Runs (G15 a), L4 a. Names are 00 § How a step is done's.

### P12a · The rewrite script, and the refusal (M)

- **Acceptance:**
  - `records_v3 <work dir> [--dry-run] [--verify all|<AER>]` ( by `docs/rules/work.md`'s rewrite rules: dry run first, a backup of every file it changes or moves, a report, refusing a work dir with a live Run). Per Run, design 02 § Old Runs: `config/` → `configs/` (`config/<point>/` → `configs/<point>/`); `points/<p>/` and `logs/<p>/` (today's `{out}`) merged into `points/<p>/`, `{out}`'s inside kept; each point's `attempts.jsonl` → `tries` rows of a fresh `live/work.db` (launch 0, `imported`) and its published copy; `launches/`, `cluster/`, `run.jsonl`, `log/` → `logs/000-imported/` as they are; `points.json` kept; a stray `*.tmp` reported, not moved.
  - Each of F1's seven forms is a fixture (built in scratch from the forms' shapes, no real study's names), and each maps; an unknown form is refused, named, and the Run left.
  - `--verify all`: each moved `identity.json` hashes to a replan's (the new planner over the moved `configs/`), and `.complete` holds it; a difference stops that Run's rewrite and names it.
  - The new readers (`runs`, `show`, `status`, `log`, `u-rec`, `results`) find an old Run by its `config/` folder and refuse: `<AER> is a Heimdall 2 Run: forge/rewrites/records_v3.py <work dir> --dry-run` (F2). `heimdall log --old <AER>` reads `logs/000-imported/` as text.
  - Dry run on a copy (in scratch, by `cp -a`, never the original) of every work dir in this PC's registry that holds records: every Run maps, `--verify all` passes; the report's counts in this step's log (no study named).
- **Check:** `$T tests/utilities/rewrite tests/core/cli/test_old_run.py`; the dry runs.
- **Files:** `framework/utilities/rewrite/records_v3.py` (the script, versioned and tested: `forge/` is not the repo's, RD16), run as `python -m utilities.rewrite.records_v3` or copied to `forge/rewrites/` when run; the readers' refusal; tests in `tests/utilities/rewrite/`.
- **Seam:** the script on each fixture form; the readers on an old Run.
- **Blocked by:** P1.
- **Log:**

### P12b · The live docs (M)

- **Acceptance:**
  - Every page round 65's `docs --drift` listed (`forge/scratch/drift-65.txt`, copied into this step at the pickup) is rewritten to the new tree or removed, in `docs/live/`; stable pages are not edited (their prose is round 67's crystallise, L8 a): each stable page whose prose is stale is named in a live page's Stable pages need.
  - The overhaul's live pages (`overhaul*.md`, `recipes-layout.md`) say what holds after the merge, each under the page cap; `docs/MAP.md` regenerated.
  - `heimdall docs --drift` lists nothing a live page has not taken up.
- **Check:** `$T tests/core/cli/test_docs.py` (or wherever `test_docs` lives after the switch); `heimdall docs --drift`.
- **Files:** `docs/live/`, `docs/MAP.md`, generated pages.
- **Seam:** `test_docs`.
- **Blocked by:** P12a.
- **Log:**

### P12c · G25's plan (S)

- **Acceptance:** `.plans/design_plans/33_registry/00_Plan.md` (design 31's G25 a): the machine's run registry rewritten small (an entry points at `records/<AER>/live/`), the local queue of launches waiting on the cores an overseer holds, what the inventory refused as G25's (V696's list: `run --queue|--queued-to|--priority|--on|--via|--overwrite-twin`, `runs`' 19 flags, `runs --clean`) each homed or retired, its own gate. Not built.
- **Check:** the developer reads it.
- **Files:** `.plans/design_plans/33_registry/` (main checkout).
- **Blocked by:** P12b.
- **Log:**

### P12d · The base on this PC (S) · L4 a

- **Acceptance:**
  - Design 07's dry solve of the base with `recipes/config/overhaul.txt`'s packages added (`pixi` in Himinbjorg's base, `--dry-run`): the lock only gains packages (no package of the base changes version or build, so no app's hash moves), the download at most 400 MB. Otherwise: stop, ⏸, the diff in this step's log.
  - Then: `base/pixi.toml` and `pixi.lock` backed up (`*.bak-<date>`), the packages installed, the list committed to `main` (`recipes/`), `bin/heimdall`'s `venv3` lines removed (round 65's Q2 a), the fast suite on the base's Python.
- **Check:** the dry solve's diff; `$T -m "not slow"` on the base's Python; `heimdall doctor`.
- **Files:** Himinbjorg's `base/` (L4 a's order), `recipes/config/`, `framework/bin/heimdall`, `framework/bin/run`.
- **Blocked by:** P12c.
- **Log:**

**Phase end:** the fast suite; the slow suite once, alone; `lint-imports`; golden.
