# P6: the work-dir rewrite, option names

As [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), with the script `forge/rewrites/05/rewrite.py`.

## P6.1 The rewrite · XS (⏸ only if the dry run finds a change)
- **What it rewrites:** in each work dir's `configs/**/*.toml` and each Run's snapshot config, a `[heimdall]` or `[heimdall.<command>]` key that this round renamed, under its new name, and a `[heimdall.doctor]` or `[heimdall.make]` table under its new command. Found while planning: no renamed option is a preference (`PREFERENCES`), so the dry run is expected to be empty.
- **Also listed, never rewritten:** each work dir's own scripts and notes that call an old spelling (`--set`, `--dry-run`, `doctor`, `make`, `rank --set`, `plot --points`). They are found with `grep -rn` over the work dir's files outside `records/`, `results/` and `.cache/`. They are the developer's, so the report lists them for the developer to change.
- **Acceptance:** the index's five steps.
- **Files:** none in git, as [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) says: `$HEIMDALL/forge/rewrites/05/`, `$HEIMDALL/forge/backups/05/`, and after the word the work-dir files the report names.
- **Check:** `taskset -c 0-5 nice -n 10 python3 $HEIMDALL/forge/rewrites/05/rewrite.py --dry-run`, then, if non-empty, the word, the write and `--verify`; `heimdall check` in each work dir.
- **Seam:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/05/work`, seeded with:
  - a script `notes/run.sh` holding `heimdall run Demo/x --dry-run`. The report lists it under "never rewritten", and after the write its mtime is unchanged;
  - a renamed preference, only if P1–P5 renamed one (none at `fc70439`). The write renames it.
- **Blocked by:** P5.4.
- **Log:** forge/rewrites/05/rewrite.py --dry-run (no write mode: nothing renamed is a preference). Seam in forge/scratch/05/work: notes/run.sh listed by hand, its mtime unchanged. The work dirs: 0 to rewrite; work dir 1 has 7 comment lines in its configs naming old spellings (--dry-run, --list, --across, --set), listed in forge/rewrites/05/report.txt for the developer. No ⏸: nothing to write.

## P6.2 The live doc's last state, the suites · XS
- **Acceptance:** `docs/live/cli-shape.md`:
  - **Now holds:** the command set and each command's one form;
  - **No longer holds:** each stable page naming a removed spelling (`grep -rln -- "--set \|--dry-run\|heimdall doctor\|heimdall make\|status --stack\|rank .*--set\|--across" docs/stable/`);
  - **Decisions:** new V ids.

  The fast and slow suites are green, each alone.
- **Files:** `docs/live/cli-shape.md`, and the regenerated `docs/MAP.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `-m slow`.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P6.1.
- **Log:** The stable pages: build.md named status --stack (fixed); stack.md and platforms.md name the stack builder's own --dry-run (kept); V119 notes V416. The live doc has the command set, V413–V417. Suites at 54b773c: fast 2783 passed, 11 skipped; slow 180 passed, 2 xfailed.
