# P4: the work dirs, the live doc

## P4.1 What the walk now refuses in the work dirs · XS (⏸ if it refuses anything)
As [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), with the script `forge/rewrites/07/rewrite.py`. It differs in one way: no key changes name, so the dry run is a **strictness report**.
- **The dry run:** for each work dir, the script loads every errand file under `configs/` and every plot document under `results/` through this round's code, with `HEIMDALL_WORK` set to that work dir, read-only. It writes each refusal to `report.txt`: the file, the key's path, the message and `home_of`'s hint.
- **⏸ if the report is non-empty.** The developer decides each line. A key whose hint names exactly one home, such as `errors` under `[plot]` → `[plot.style.curves] errors`, can be moved by the script's write, on the developer's word, with the backup first. A key with no home, or two, is the developer's to fix by hand.
- **Acceptance:**
  - `forge/rewrites/07/report.txt` exists, one line per refusal: the file, the key's path, the message and the hint;
  - if it is empty, the step closes with "nothing refused" in the log;
  - otherwise ⏸. After the developer's word, each line is either moved by the script (one home, the backup first) or named in the log as the developer's to fix by hand;
  - then the same loads refuse nothing the script moved, and `heimdall check` is clean in each work dir.
- **Files:** none in git, as [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) says: `$HEIMDALL/forge/rewrites/07/`, `$HEIMDALL/forge/backups/07/`, and after the word the work-dir files the report names. A backup is written only if a key is moved.
- **Check:** the dry run; if the word is given, the write and `--verify` (the same loads, now with no refusal); `heimdall check` in each work dir.
- **Seam:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/07/work`, seeded with:
  - `errors = "band"` directly under one errand file's `[plot]`. Its line's hint names `[plot.style.curves] errors`, and the write moves it there;
  - a plot document with `zz_unknown = 1` in its `[plot]`. Its line names no home, and the write leaves it.
- **Blocked by:** P3.2.
- **Log:** nothing refused. Seam (`forge/scratch/07/work`): `errors = "band"` under jets.toml's [plot] and a plot document with `zz_unknown = 1`; the dry run listed both (`errors` → moves to [plot.style.curves] errors; `zz_unknown` by hand), the write moved `errors` (a valid TOML table after), `--verify` checked, a clean copy refused nothing. The work dirs, against the round's start (3d5a32e, a worktree since removed): work dir 1 36 refused, 0 new; work dir 2 2, 0 new; work dir 3 1, 0 new (`forge/rewrites/07/report.txt`). Those refusals are the ones logged before (work dir 1's legacy files, among them).

## P4.2 The live doc's last state, the suites · XS
- **Acceptance:** `docs/live/schema-walk.md`:
  - **Now holds:** the walk and its two trees; a plot document checked as a config is; the figure classes' file and its fields;
  - **No longer holds:** each stable page that says a document's `[plot]` is not checked, or describes `check_plot`'s rules as code (`grep -rln "check_plot\|FIGURE_PLANS\|not checked" docs/stable/`);
  - **Decisions:** new V ids (the next free ones).

  The fast and slow suites are green, each alone.
- **Files:** `docs/live/schema-walk.md`, and the regenerated `docs/MAP.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `-m slow`.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P4.1.
- **Log:** live doc at its last state: the walk, the trees, a document walked, the figure classes, the figures cache and `_cached`; V421, V422. Stable pages edited in place: validation.md's C1, extending.md's figure class steps. Suites: see the Progress.
