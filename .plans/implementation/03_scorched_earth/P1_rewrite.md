# P1: the work-dir rewrite, before anything is deleted

Verified when the dry run's report exists. If the report is non-empty, the developer has given their word and the files are written. Each written file then loads strictly to what it loaded leniently before, and plans to the same identities.

This is [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), with today's converters, run while they still exist. A second, mechanical part (`[file] schema`, `[errand] run`) is P2.4's, because today's loader does not yet take `configuration`. Its files are listed in this report too, so the developer's one word covers both writes.

## P1.1 The script and its dry run · M
- **Where:** `$HEIMDALL/forge/rewrites/03/rewrite.py`. It is never in the package and never committed (`forge/` is in `.gitignore`). It imports `runner` from `$HEIMDALL/framework` (`sys.path.insert`), run with the stack loaded.
- **What it reads:** each work dir of `~/Himinbjorg/workdirs.toml`, in that file's order. In the report and the round's files they are "work dir 1" and "work dir 2", never named.
- **The mirror:** `forge/rewrites/03/mirror/<n>/` holds a copy, at the same relative paths, of:
  - the work dir's marker file and `configs/` whole;
  - each Run's `records/<A>/<E>/<R>/config/` whole (its snapshot and cards);
  - each `records/<A>/<E>/<R>/points/*/provenance.json`;
  - each `results/**/plot.toml`, `results/**/report.toml`, `results/**/statistics/*/statistics.json` and `statistics.csv`;
  - each file that `migrate.format_files("")` lists.
  The script sets `HEIMDALL_WORK` and every root `paths` resolves for a work dir (`configs_root`, `records_root`, `results_root`, `reports_root`) to the mirror's. Every converter then runs in the mirror, never in the work dir.
- **The before, from the work dir itself** (today's code, read only): for every errand file (`house.config_names()`) and every configuration, `config.load(name, strict=False)`, then each point's `record.identity(tools.plan_point(...))`, as `tests/runner/test_v3.py`'s `_identities` does. The same is done for every Run's snapshot (`record.read_snapshot`, then its config loaded from `config/`). The results are written to `forge/rewrites/03/before-<n>.json`, mapping `file|configuration|point` to its identity. Each plot document's `plotdoc.load(...)` tables (`plot`, `stats`, `ranking`) and each recipe's `config.renamed(...)` tables are dumped as JSON beside it.
- **The changes, in the mirror, in this order:**
  1. `migrate.errand_changes(mirror, migrate.names_changes(mirror))`: the Assignment/Errand names in configs, snapshots with their digests, provenance, plot documents and recipes;
  2. `migrate.plan(names, v3=True)` for every errand file: v2 to v3, and every older form in today's;
  3. `plotdoc.upgrade(path)` for each document where `plotdoc.needs_upgrade(path)`;
  4. `migrate.upgrade_file(path)` for each file `format_files` lists, and the `.bak` it writes in the mirror deleted;
  5. each `statistics.json` of format 1 or 2 rewritten as `stats.table.upgraded(raw)` (format 3), and its `statistics.csv` header's metric ids through `stats.metrics.resolve`; a `statistics.csv` with no sidecar (format 1) is not rewritten, but listed for P1.2's re-measure;
  6. after each file a converter changed, each snapshot's digest in `snapshot.toml` is recomputed with `migrate.snapshot_text`.
- **The after, from the mirror:** the same identities with `strict=True` (today's strict load refuses every old form), and the same tables of each document and recipe.
- **The report, `forge/rewrites/03/report.txt`:**
  - per work dir: each changed file's unified diff (`migrate.diff`);
  - the format-1 tables to measure again, with the command `heimdall plot <AER> --stats-only` and their page count;
  - **"P2.4 will also change:"** each file holding a `[file] schema` line, an `[errand]` key `run`, or an override `errand.run=` (in `snapshot.toml`'s `sets`, a `provenance.json`'s `sets`);
  - last, `identities: <n> equal, 0 differ` per work dir. A difference fails the step, and nothing is written.
- **Acceptance:**
  - the report exists, and no work-dir file's mtime changed (the script compares each file's `stat` before and after);
  - every identity is equal, and every document's and recipe's tables are equal.
- **Files:** none in git: `$HEIMDALL/forge/rewrites/03/rewrite.py`, `report.txt`, `before-<n>.json`, the dumped tables and `mirror/` (`forge/` is in `.gitignore`). Nothing in a work dir.
- **Check:** `cd ~ && taskset -c 0-5 nice -n 10 python3 $HEIMDALL/forge/rewrites/03/rewrite.py --dry-run && tail -3 $HEIMDALL/forge/rewrites/03/report.txt`. The tail shows `0 differ` for each work dir.
- **Seam:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/03/work`:
  - with no seed: the fixture is v3 already, so the report holds no diff and `identities: <n> equal`, which proves the comparison runs;
  - seeded with `tests/runner/test_v3.py`'s `V2` text (a whole v2 errand file, written at `:123`) as one errand file of the copy: the report holds its diff, and its identities are equal before and after.
- **Blocked by:** round 02's close.
- **Log:**
  - 2026-11-25: `forge/rewrites/03/rewrite.py` (`--dry-run`, `--write`, `--verify`; `--work`, `--out`). The mirror holds the work dir's top-level files, `.vscode/`, `configs/`, each Run's `config/`, `points.json`, `provenance.json`, `identity.json`, and results' `plot.toml`, `report.toml`, `statistics.json`/`.csv`. Its other folders (modules, datasets, build) are links, and every write is refused unless it is the mirror's own file. The before is read from the work dir (lenient), the after from the mirror (strict): every configuration of every errand file (each read for its own configuration, V179), and every Run's snapshot. Tables: each document's `plot`/`stats`/`ranking` and each recipe as `config.renamed` reads them (lenient before, refusing after), and each statistics table as format 3 reads it. Deviations in Implementation_Notes.md.
    - **Seam** (a copy of the built scratch work, `forge/scratch/work`, since the plain fixture has no builds: 8 of its 11 files could not be planned): unseeded, 12 files change, all comment lines (`hep run` → `heimdall run`, migrate's old-name rules); identities 193 equal, 0 differ. Seeded with test_v3's `V2` as `configs/Demo/pair_v2.toml`: 13 files; that file converted to v3; identities 196 equal, 0 differ. Then `--write` on the copy: 13 files, a 13-entry tarball; `--verify` 196 read, 0 differ. With `events` changed 10 → 11 by hand, `--verify` exit 1, naming `Demo/pair_v2` and its 3 points. The copy was then deleted.
    - **The dry run** (no work-dir file's mtime or size changed: the script checks each file it copies):
      - work dir 1: 5 files change (a `legacy/` errand file naming the retired `yoda` backend, and two statistics tables of format 2 with their CSVs); identities 7698 equal, 0 differ; tables 626 equal, 0 differ; that `legacy/` file now reads, 13 points that were unread before; 509 files for P2.4; 15 errand files not converted, all unreadable today too (an import fragment, an assignment that does not match its folder, a value not in its quantity);
      - work dir 2: no file changes; identities 55 equal; tables 6 equal; 6 files for P2.4; 1 import fragment not converted;
      - work dir 3: 6 files change by migrate's old-name rules (its `Makefile`, `CMakeLists.txt` and 4 under `configs/`; in the `Makefile`, `$(HEP_INSTALL)` becomes `$(HEIMDALL_INSTALL)`, a line that does something); identities 3 equal; 1 file for P2.4; 3 errand files not converted (one is not TOML, two use a `[schema]` table older than migrate knows), all unreadable today too;
      - no table of format 1 to measure again.
    - **Report:** `$HEIMDALL/forge/rewrites/03/report.txt`. Not empty: ⏸ at P1.2.

## P1.2 ⏸ The word, then the backup and the write · S
- **If the report holds no change and no "P2.4 will also change" file:** the step closes with "nothing to rewrite", said in the log. P2.4 then also has nothing to do.
- **Otherwise ⏸:** the round stops and says where the report is, how many files each work dir has, how many format-1 tables need measuring again, and what that measuring costs in pages. The developer's word in chat starts the rest. It also covers P2.4's write of the files listed under "P2.4 will also change".
- **The write, after the word:**
  1. `tar czf $HEIMDALL/forge/backups/03/workdir-<n>.tgz` of exactly the files the report names, for both parts, with paths relative to the work dir;
  2. each mirror file copied over its work-dir file (`shutil.copy2`);
  3. each listed format-1 table measured again with `heimdall plot <AER> --stats-only`, one at a time, under `taskset -c 0-5 nice -n 10`.
- **Acceptance:**
  - the script's `--verify` mode reads the work dirs themselves (no mirror) strictly and finds every identity equal to `before-<n>.json`;
  - `heimdall check` is clean on every errand file of each work dir;
  - the tarball's file count equals the report's.
- **Files:** none in git: `$HEIMDALL/forge/backups/03/workdir-<n>.tgz`; in each work dir, exactly the files the report names; each listed format-1 table's `statistics/` folder, measured again.
- **Check:** `taskset -c 0-5 nice -n 10 python3 $HEIMDALL/forge/rewrites/03/rewrite.py --verify`, then `heimdall check` in each work dir (with no name it checks every errand file, and exits 2 if any fails), and `tar tzf $HEIMDALL/forge/backups/03/workdir-<n>.tgz | wc -l`.
- **Seam:** `--verify`, proven on the fixture copy of P1.1's seam before the work dirs:
  - after the write there, it finds every identity equal to the copy's `before-<n>.json`;
  - with one value of one fixture config changed by hand in the copy (a vary's first value), it fails, naming that file and its points. The copy is then deleted.
- **Blocked by:** P1.1.
- **Log:**
  - 2026-11-27: the developer's word in chat ("Write the workdirs"). The dry run was redone first: the report is byte-equal to 11-25's. `--write` gained two guards: a file whose sha256 differs from the dry run's (now kept in `before-<n>.json`) is not written, and neither is a file with uncommitted changes in the work dir's git (assumption 2). Either blocks that work dir only.
    - work dir 1: 5 files written, `forge/backups/03/workdir-1.tgz` holds 5; `--verify`: 7698 identities, 0 differ; 626 tables, 0 differ;
    - work dir 2: nothing to write; `--verify` 55 and 6, 0 differ; `heimdall check` exit 0;
    - work dir 3: **blocked**: its `Makefile` and 3 of its `configs/` files are uncommitted in its git (Implementation_Issues.md);
    - `heimdall check` in work dir 1: exit 2, 16 files fail, none of them written by the rewrite. 12 were unreadable before (P1.1's list). 4 fail on the study's own values: a pdf tag not in its quantity (3 files), a set naming a pdf no point has (1). Not the rewrite's to fix; reported.
    - No format-1 table to measure again.
  - 2026-11-27, work dir 3 on the developer's word: a fresh dry run (`--work <it> --out forge/rewrites/03/wd3-p1`, so P1's own records stay) found the 6 files P1's report named, now with P2.4's line in one; `--write --approved` wrote them, backup `forge/backups/03/workdir-3.tgz` (6); `--verify` against its fresh before: 3 read, 0 differ. Its check still fails on 3 files no rewrite can mend: one has merge-conflict markers from line 1 (the developer's to resolve), and two are an old schema-2 form that the code before this round could not read either.
