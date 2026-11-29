# P4: the rewrite, the live doc

## P4.1 The rewrite · S (⏸ if the dry run finds a change, which it will)
As [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), with the script `forge/rewrites/09/rewrite.py`:
- **What it rewrites,** in each work dir's `configs/**/*.toml`, its style files (`root_style`, now `style_file`), each Run's snapshot config and each `results/…/plot.toml`: every old path of P1's table (and of P3.1's renames) moved to its new path, through the table `OLD_TO_NEW`, which the script imports from `tests/runner/test_plot_tree.py`'s copy so there is one table. A key under `[plot.style]` or a figure's `style` moves to the tree's table.
- **Acceptance:** [the index's five steps](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), for every row of `OLD_TO_NEW`:
  - `forge/rewrites/09/report.txt` exists, and the round stops at ⏸ with its path;
  - after the word, the backup and the write. `--verify` finds identities, and each Run's `plot --plan` pages, equal to the dry run's;
  - then the script's `--check` prints no key that `OLD_TO_NEW` names as old, in any file of either work dir;
  - `heimdall check` is clean in each work dir.
- **Files:** none in git, as [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) says: `$HEIMDALL/forge/rewrites/09/`, `$HEIMDALL/forge/backups/09/`, and after the word the work-dir files the report names.
- **Check:** `taskset -c 0-5 nice -n 10 python3 $HEIMDALL/forge/rewrites/09/rewrite.py --dry-run`, then the word, the backup, the write and `--verify`; `heimdall check` in each work dir; `heimdall plot <A>/<E>/<R> --plan` for one Run of each.
- **Seam:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/09/work`, seeded with:
  - one errand file holding three of `OLD_TO_NEW`'s old paths, from its first, middle and last rows;
  - a style file holding one more.

  The write moves each to its new path and changes nothing else, and `--check` then prints nothing.
- **Blocked by:** P3.1.
- **Log:** 2026-11-29, written (the developer's word: "backup, write, verify").
  - **The script's three fixes before the write,** found by the dry run on real files: a `#` comment inside a multi-line value hid every later line from the bracket count (one apostrophe in a comment swallowed the rest of a file); an inline table whose own key goes (`[plot.style] legend = { … }`, a figure's `style = { ratio = { … } }`) is moved leaf by leaf into tables, so it cannot meet a moved switch in one table (`ratio = true` and `style.ratio.range`); one whose key stays (`d01 = { … x_range … }`) stays inline.
  - **The seam:** `forge/scratch/09/work`, seeded with `plot.formats`, `plot.style.data.marker_size` and `figure.y_label` (OLD_TO_NEW's first, middle and last rows) and a style file's `page.dpi`. The write moves the four and nothing else (16 diff lines, the comments kept), and `--check` prints nothing. Rerun after each later fix.
  - **The write:** 426 files (work dir 1: 415, work dir 2: 8, work dir 3: 3), none by hand; `--verify` finds each reading as its keys moved; `--check` finds no old key in work dirs 1 and 2.
  - **Two fixes after:** `--check` read the new `ratio` table as the old switch (`ratio` is a prefix of `ratio.show`): a row whose new path extends its own name now moves only on an exact match. Work dir 3's one configuration (`<config>.toml`), a file of no errand of this Heimdall (it fails `heimdall check` before and after), held non-look keys in `[plot.style]` (`name`, `font_size`, `dpi`, `formats`, `ratio`) that the write lifted into `[plot]` as they were. An unknown style key is now by hand, and the file was put back from `workdir-3.tgz` byte for byte. It is with work dir 3's conflicts, for the developer.
  - **`heimdall check`:** no failure names a `[plot]` key. Every failure predates the round: `[errand] plot` (round 04's, its rewrite not yet ordered), `[prelim]`, a missing import, and work dir 3's files of no errand.
  - **`plot --plan`:** one Run of work dir 1 (6 page cells, 30 curves) and one of work dir 2 plan as before.
  - **A second miss: a study was running in work dir 1 during the write.** A `run` of one of its errands, started 2026-11-28 10:29, was live. Its snapshot config and plot document were rewritten under it. Its points are the tools' and safe; at its end its code, loaded before the round, writes its plot document in the old spelling and may fail to draw. Either way `heimdall plot` redraws it, after `rewrite.py --files <its plot.toml>`. A write into a work dir must first check `heimdall runs` for a live run there.
  - **A mistake: work dir 1's backup was overwritten.** The seam's rerun after the write wrote its own backup to the real name, `forge/backups/09/workdir-1.tgz`. Rebuilt: 408 of the 415 originals, each from round 03's mirror (`forge/rewrites/03/mirror2/1/`), kept only where today's rewrite of it is the file now, byte for byte: `forge/backups/09/workdir-1-recovered.tgz`. The 7 not rebuilt (5 new since round 03, 2 plot documents changed since) are listed in `workdir-1-unrecovered.txt`; they read as their keys moved, so only their old text is lost. Work dirs 2 and 3's backups are whole. The script now refuses to overwrite a backup, and a `--work` seam writes under `forge/scratch/09/` only.

## P4.2 The live doc's last state, the suites · XS
- **Acceptance:** `docs/live/plot-tree.md`:
  - **Now holds:** the tree, its table of moves, and the spelling rule;
  - **No longer holds:** each stable page naming an old path (`grep -rlnE "x_range|y_range|x_gutter|legend_header|legend_metric|use_data|plot\.style|root_style" docs/stable/`);
  - **Decisions:** new V ids (the next free ones).

  The fast and slow suites are green, each alone.
- **Files:** `docs/live/plot-tree.md`, and the regenerated `docs/MAP.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `-m slow`.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-29: the drawing suites (test_plot_stage, test_heimdall_plot, test_paint, test_paint_bins, test_one_meaning, test_report_draw, test_line_width) at `b9ace3b`, in a worktree, alone: 302 passed, 4 failed, all `test_line_width.py`'s, which still passed `page.dpi` (round 09's `output.dpi`): Paint refused `[style] has no key 'page'`. Fixed in the test; its 6 pass. The full slow suite runs once, at the end of round 11.

