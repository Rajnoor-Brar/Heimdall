# Round 67 · P1 · The work dir on this PC

L5 a, round 66's Q5 a. The script is `framework/utilities/rewrite/records_v3.py`, run on the base's Python; what it does to a Run is `docs/live/overhaul-old-runs.md` (on `overhaul` until the merge):

```
records_v3.py <work dir> --dry-run            says what each Run would become, its identities checked; writes nothing there
records_v3.py <work dir>                      rewrites each Run whose identities hold
records_v3.py <work dir> --verify all         plans every rewritten Run again
records_v3.py <work dir> --configs [--dry-run]  `parallelism` to `[local] workers` in the errand files
```

`--accept` is not used (your word, 2026-12-22). Each use writes its record to `~/Himinbjorg/forge/rewrites/records_v3/`.

**Known from round 66's trial on a copy** (33 Runs): 32 rewritten, 1 left (1,134 points), 1 moved and said, as its card is gone; no file lost; the library's hashes unchanged; `--configs` changed 21 files in 38 s, and 15 errands or configurations did not plan, each refused by Heimdall 2 in the same words.

### P1a · The dry run on a fresh copy (S) · before the merge

- **Acceptance:**
  - The records, `configs/` and `results/`' plot documents copied into `forge/scratch/r67/` by `cp -a`, links kept as links, so the library is only read. Counted: Runs, points, links, errand files with `parallelism`, stray `*.tmp`.
  - From the worktree: the dry run, the real one, `--verify all`, `--configs` on the copy. The report differs from the trial's by Runs made since alone, each named.
  - Every errand planned: no point to rerun that `main` did not name before the merge.
  - **The way back,** tried on the copy: the backup restored, its tree equal to the first by checksum.
  - One archive made before the merge, from the removable drive, reinstated in scratch and rewritten.
- **Check:** the script's reports and the two checksum lists, in this log.
- **Blocked by:** P0b. The removable drive mounted, for the archive.
- **Log:**

### ⏸ P1b · The original (S) · on your word, right after the merge

- **Acceptance:**
  - `heimdall runs` lists nothing live, and no other session uses the work dir. At least three times the records' size is free.
  - The dry run says what P1a's said.
  - Hashes taken: each app in `~/Himinbjorg/apps`, each library entry's `.complete`; `git status` of the work dir kept.
  - Your uncommitted edits there committed by path; the backup written (`tar`, links as links) and read back; the script; then `--configs`, its changes a commit of their own. Not pushed.
  - A Run that does not verify is left as it is and named (Q6 a).
  - The backup zipped to the removable drive (Q3), once it is mounted and has room; unpacked in scratch and compared.
- **Check:** the script's report: Runs rewritten, Runs left (1 expected), files changed (21 expected).
- **Blocked by:** P0c.
- **Log:**

### P1c · The checks (S)

- **Acceptance:**
  - `--verify all` clean. The hashes of P1b are equal.
  - `heimdall runs`, `status`, `show`, `log`, `log --old` and `run <errand> --plan` read three Runs: the largest, one of pooled points, one with failed points. A finished point is not planned again. `heimdall runs` names the one Run left.
  - The configs' diff shown to you.
  - Nothing is run or drawn in the work dir.
- **Check:** each command's output, in this log.
- **Blocked by:** P1b.
- **Log:**
