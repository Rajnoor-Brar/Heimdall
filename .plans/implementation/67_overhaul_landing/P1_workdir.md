# Round 67 · P1 · The errand files on this PC

Q6, your word (2026-12-22): "dont bother with existing results/records". So no old Run is rewritten, here or on a cluster. `records/`, `results/` and the library are neither changed nor deleted. Only the errand files change: `parallelism`, which the new tree refuses, becomes `[local] workers`.

```
records_v3.py <work dir> --configs --dry-run    the diff, written nowhere
records_v3.py <work dir> --configs              changes the files, keeps each as it was, then plans one point of each configuration
```

The script is `framework/utilities/rewrite/records_v3.py`, on the base's Python.

**What an old Run is to the new Heimdall** (read in the code at `b4617217`; `docs/live/overhaul-old-runs.md`):
- `heimdall runs` counts it and does not list it. `show`, `status`, `log`, `plot` and the results API refuse it by name. Its drawings, tables and data files stay where they are, to open by hand.
- An errand whose Runs are numbered gets a new number beside it (`serials.choose`: an old Run has no baseline there).
- An errand with one fixed folder, or a `serial` set to an old Run's number, is refused (`planning.refusals`): it needs another `serial`, or its old folder moved, and that is yours to choose.
- A point in the library is used again when its identity is the same.
- The rewrite stays in the tree, so a Run you miss can still be rewritten, by hand, later.

### P1a · On a copy (S) · before the merge

- **Acceptance:**
  - The work dir's `configs/` copied into `forge/scratch/r67/`; the dry run, then the real one there. Round 66's trial changed 21 files in 38 s; 15 errands or configurations did not plan, each refused by Heimdall 2 in the same words. Anything else is named.
  - An old Run stood in scratch by a numbered errand and by one of a fixed folder: the first launches beside it, the second is refused, as said above.
  - The errands with a fixed folder that holds an old Run, listed for you.
- **Check:** the script's report and the list, in this log.
- **Blocked by:** P0b.
- **Log:**

### ⏸ P1b · The original (S) · on your word, right after the merge

- **Acceptance:**
  - `heimdall runs` lists nothing live, and no other session uses the work dir.
  - Your uncommitted edits there committed by path; then `--configs`, its changes a commit of their own, the diff shown to you. Not pushed.
  - `git status` of the work dir shows no other change; `records/` and `results/` are not written.
  - One numbered errand planned with `run <errand> --plan`: a new number, nothing run.
- **The way back:** `git revert` of that commit.
- **Check:** the script's report (21 files expected) and the plan's output, in this log.
- **Blocked by:** P0c.
- **Log:**
