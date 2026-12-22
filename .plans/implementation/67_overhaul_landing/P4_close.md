# Round 67 · P4 · The issues, clean-up and close

### P4a · Every open issue against the new tree (M) · Q7 a

- **Acceptance:** each open issue of `Issues.md` read against `main` as it is now:
  - what it describes is gone with the old tree (I-267 is one): closed, a line in Notes saying what was looked at;
  - it still holds: its paths and names corrected, its check runnable on the new tree;
  - it cannot be told by reading: said so, left open.
  - No code is changed. A new fault found on the way is an issue of its own.
  - `implementation/00_Index.md`'s unwritten rounds 14 to 20: each row's issues as they then stand; a round with none left is dropped.
- **Check:** a count in Notes: open before, closed, corrected, left; `$T tests/test_docs.py`.
- **Blocked by:** P3g, so that a page an issue cites is the page as it is.
- **Log:** 2026-12-22: 146 open before, 43 closed, 18 corrected, 103 left (82 issues, 21 ideas), I-321 to I-323 among them ([Notes](../../Notes.md)).

### P4b · Clean-up (S) · L9 a

- **Acceptance:** looked at first, each then removed:
  - the worktree `~/Github/Heimdall-3`, its tree clean and its branch merged (`git worktree remove`, never `--force`);
  - `~/Himinbjorg/venv3` (270 MB) and `forge/scratch/v3/` (152 MB), once nothing names them (`grep` over `bin/`, `Makefile`, `env/`, `tests/`: the golden's forge is `v3`, I-293, so that test is given its own place first);
  - round 66's scratch: `forge/scratch/r66/` (5.1 GB), `r66.sh`, `r66-timing/`; round 67's;
  - the branch `overhaul`, here (`git branch -d`) and on `origin`: the developer said "Delete" (2026-12-22), at the close; `origin`'s `d6744777` was looked at, `main` holds every commit of it;
  - the base's `*.bak-2026-12-22`, once P2 passed.
  - The tag `heimdall-2-final` stays. `utilities/rewrite/records_v3.py` stays, for an old Run you miss (Q6). Seven other old worktrees and five old branches are not this round's: listed in Notes for you.
- **Check:** `git worktree list`, `git branch -a`; `heimdall doctor`; the fast suite on `main` with `venv3` gone.
- **Blocked by:** P2c, P3g.
- **Log:**

### P4c · The round's end (S)

- **Acceptance:** both suites on `main`, in parts, light and capped; the report; then stage 4 by another session and the close. Design 31 closes with this round: its folder leaves `.plans/`, its decisions are in the stable pages (P3g), what it left open is in Issues. Round 68 is design 33 (Q8 a).
- **Blocked by:** P4a, P4b.
- **Log:**
