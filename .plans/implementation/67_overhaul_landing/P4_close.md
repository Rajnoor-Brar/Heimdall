# Round 67 · P4 · Clean-up and close

### P4a · Clean-up (S) · L9 a

- **Acceptance:** looked at first, each then removed:
  - the worktree `~/Github/Heimdall-3`, its tree clean and its branch merged (`git worktree remove`, never `--force`);
  - `~/Himinbjorg/venv3` (270 MB) and `forge/scratch/v3/` (152 MB), once nothing names them (`grep` over `bin/`, `Makefile`, `env/`); round 66's and 67's scratch too;
  - the branch `overhaul`, here (`git branch -d`) and on `origin`.
  - The tag `heimdall-2-final` stays. The backups here go once their zip on the removable drive is proven (Q3); the zip stays. Other old worktrees and branches are not this round's: listed in Notes for you.
- **Check:** `git worktree list`, `git branch -a`; `heimdall doctor`; the fast suite on `main` with `venv3` gone.
- **Blocked by:** P2c, P3g.
- **Log:**

### P4b · The round's end (S)

- **Acceptance:** both suites on `main`, in parts, light and capped; the report; then stage 4 by another session and the close. Design 31 closes with this round: its folder leaves `.plans/`, its decisions are in the stable pages (P3g), what it left open is in Issues. G25 (design 33) is next.
- **Blocked by:** P4a.
- **Log:**
