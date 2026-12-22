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
- **Log:** 2026-12-22, before P0b ended (it needs no code of P0). A copy without `records/` and `results/`. Dry run and real run: 21 files changed, none left, 15 errands or configurations that do not plan, the same in both. Heimdall 2, asked on the unchanged copy, refuses the same 15 at the same place. Nothing else to name; three errands have a `[slurm]` table whose cores `parallelism` set too, and the script says so.
  - Trial launches, 5,000 events a point, an old Run stood at `01_`: the numbered errand ran as `02_` and ended `done`; the one with a fixed `serial` was refused, naming the old Run (exit 2). The old Run's files are the same after both.
  - Of the configurations that plan, 4 of one errand (a fixed `serial`) meet an old Run in their folder and are refused after the merge. Their names are given to the developer, not here. 214 meet no old Run of their label, 22 have one beside a free number.

### ⏸ P1b · The original (S) · on your word, right after the merge

- **Acceptance:**
  - `heimdall runs` lists nothing live, and no other session uses the work dir.
  - Your uncommitted edits there committed by path; then `--configs`, its changes a commit of their own, the diff shown to you. Not pushed.
  - `git status` of the work dir shows no other change; `records/` and `results/` are not written.
  - One numbered errand planned with `run <errand> --plan`: a new number, nothing run.
- **The way back:** `git revert` of that commit.
- **Check:** the script's report (21 files expected) and the plan's output, in this log.
- **Blocked by:** P0c.
- **Log:** 2026-12-22, on the developer's word ("Convert them"). Nothing live there. Their three edited files committed by path, untracked files left; the dry run as on the copy (21 files, the same 15 that do not plan), then the real one, a commit of its own: `parallelism` and nothing else, but a last newline in three. A numbered errand plans with a new number, nothing run. Neither commit is pushed. `records/` and `results/` were not written by it; the developer's own launch, a minute later, was the first there. Three errands have a `[slurm]` table: `[slurm] sizes` sets their jobs' cores now.
