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
  2026-12-23, each looked at first:
  - Removed: the worktree `~/Github/Heimdall-3`, `~/Himinbjorg/venv3`, the branch `overhaul` here and on `origin` (`main` holds both tips), round 66's scratch but for one part (4 GB).
  - **Kept, on the developer's word:** `forge/scratch/r66/old` and `r66/try-w0` (1.4 GB). They are copies of a real study's records from before its conversion, with the Runs' logs; the study was archived since, without logs (`archive` deleted what it left out; it packs them now, V748), so these may be the only copy.
  - `forge/scratch/v3` stays: it is the tests' own folder (`tests/conftest.py`), not a leftover.
  - The fast suite on `main` with `venv3` gone: 6,088 passed, one failed under load and passes alone (a quorum test, in Issues), the golden as recorded.
  - Not this round's, for the developer: the branches `context`, `copilot`, `look`, `names`, `report` and seven worktrees (`cf03-old`, `mpl-only/head-wt`, `round44/wt`, `round49/ed`, `round49/wt`, `round50/wt`, `round50/wt_p1`). Every one's commits are in `main`; `round44/wt` has 5 uncommitted changes and `round49/ed` 2. `heimdall-2-final`'s worktree is the way back's.
  - Later that day, on the developer's word: the seven worktrees removed (the two with uncommitted changes kept as patches in `~/Himinbjorg/forge/backups/worktrees-2026-12-23/`); the five branches stay.
  - A real study's plugins and modules rebuilt here and on `hpc` for Pythia 8.319 and Rivet 4.1.5; its eleven errand files that did not load, and a twelfth that failed in planning, corrected; the copies from before are in `backups/workdir-2026-12-23/`. The seven others that do not load alone are files others import.
  - Round 67's scratch but the test forges, and the base's `*.bak-2026-12-22` here and on `hpc`: removed after a look.

### P4c · The round's end (S)

- **Acceptance:** both suites on `main`, in parts, light and capped; the report; then stage 4 by another session and the close. Design 31 closes with this round: its folder leaves `.plans/`, its decisions are in the stable pages (P3g), what it left open is in Issues. Round 68 is design 33 (Q8 a).
- **Blocked by:** P4a, P4b.
- **Log:**
  2026-12-23, after 67.1: both suites on `main` pass (counts in `67.1_commands.md`), in parts, light and capped. `param` is left as it is, on the developer's word (P2c). Left: the review by another session, then the close. `forge/scratch/r67` holds the five built test forges for that review, and goes with it.
