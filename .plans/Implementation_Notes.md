# Implementation notes: the restructure rounds' decisions and facts

Consolidated 2026-11-29 from rounds 01 to 11's `Implementation_Notes.md` and their phase logs. These are the decisions the plans did not cover, taken during a build, and the facts found about the developer's files. The gate answers (Q, G, N) are in the index, and each round's decisions the code relies on are in its live doc (`docs/live/`, V385 to V433). The full text is in git at `b0459bc`: `git show b0459bc:.plans/implementation/<round>/Implementation_Notes.md`. Rounds 04, 05 and 07 wrote none: their choices are in their phase logs.

## Off-plan decisions

### Round 01: the queue and jobs
- `prioritise` is refused while a queue ask is held.
- `runs --cancel` is new: it removes a queued job. `stop --hold` keeps the followers waiting.
- `forget` is for a paused entry only.
- In the live view, `q` is "leave".
- `watch Demo/jets` (a configuration as the target) is refused.
- Shell completion gives the kinds of target. `--jobs JOB M` checks that JOB exists.

### Round 02: the live view
- The seam is at height 7.
- The statistics total stays the number of pages read.
- The pre and post count is its own section.

### Round 03: scorched earth
- The seam used the scratch work dir as built.
- Unreadable files are listed by the rewrite, not skipped silently.
- About 90 tests wrote v2 files. They now write v3 through `helpers.file_text`. The tests of v2 alone were deleted.
- Run folders are numbered.
- The SIGUSR2 test is fixed.

### Round 06: the v3 model
- `Errand.pick(name)` is the one way to pick a configuration.
- `plotdoc.known`'s `hasattr` check was a P2 regression, fixed in `30e56e0`.

### Round 08: the mpl backend
- Paint resolves the `auto` and `best` legends.
- The ratio rule uses the correct mean (the developer's choice).
- Palatino in Paint's PDF and EPS: rename the font, then embed P052 with `gs` (option (a), answered 2026-11-23). Without `gs`, Paint warns once and keeps Times.
- `legend.inset` is 12 pt. `axes.frame_width` is added. Paint's PDF line widths are fixed.
- mpl's z range is ROOT's.
- `markers.toml` lives beside `base.toml` (`src/Apps/Paint/markers.toml`). All three readers share one file, and Paint reads the name itself.
- Both backends apply alpha. Paint's PNG is RGBA, through libpng.
- `"auto"` is a scale. `symlog` and `logit` are drawn by both backends (N9).
- `palettes.toml` is in `framework/plot/`. `palettes` is in `PLUGINS_MAY_IMPORT`.
- The colour check is an AST scan.

### Round 09: the plot tree
- The developer's word on 2026-11-29: build the tree as written. The rewrite may back up, write and verify without a further pause.
- A key whose new path extends its own name (`ratio` → `ratio.show`) moves only on an exact match.
- The key moves, OLD → NEW, for example `plot.x_range` → `plot.axes.x.range` and `plot.style.page.dpi` → `plot.output.dpi`. The full table is round 09's P1.1, and the schema holds the result.

### Round 10: vocabulary
- **D1:** `heimdall tag` → `heimdall mark`, and the whole family with it: the across axis `@tag` → `@mark`, and `untagged` → `unmarked`. A mark is never hashed, so no point reruns.
- **D2:** a merge entry's `tag` stays: it is that value's part of the merged point's name.
- **D3:** a Run's labels stay labels.
- **D4:** a tool's "tag" is wording only. The provenance field `tag` is kept.
- **D5:** the registry's `configuration_tags` and a failure log's `tag` line stay as they are: they are storage, live state under `runs/`.
- **D6:** "the numbers" becomes "the metrics" only where it means the metrics. "How the numbers are made" (V295) keeps its title.

### Round 11: code health
- `bars.py` is the one `LEFT` entry. It is a plugin loaded by its path.
- `record_snapshot` and `sweep_sets` rank above their old files.
- The style-file cache is keyed on the text, not the mtime (V433).
- Five unused names were deleted: `check_stats`, `check_ranking`, `from_in`, `place_last`, `own_stats`.
- No module re-exports another's names, and a test patches a name where it is looked up (V431). `statstable` keeps its one re-export.

## Facts about the developer's files

- Three work dirs, numbered in `workdirs.toml`'s order. Work dir 3 is a git repository with uncommitted changes. It was written on the developer's word (round 03), and its conflicts remain (Implementation_Issues W1).
- Round 05's rewrite found nothing to rewrite. Work dir 1 has 7 comment lines naming old options.
- Rounds 06 and 07 found nothing to rewrite. Round 07 found nothing newly refused.
- Round 08 found nothing to rewrite. Its dry run's `--plan` wrote 42 plot documents and recipes in work dir 1, kept on the developer's word.
- Round 09 wrote 426 files, verified. A study ran in work dir 1 during the write. The seam overwrote work dir 1's backup, which was rebuilt for 408 of its 415 files. One configuration of work dir 3 was restored from its backup.
- Round 04's write is held: 148 files in work dir 1, 3 in work dir 2.
- Backups and rewrite scripts are under `forge/backups/<round>/` and `forge/rewrites/<round>/`. They are disposable once the developer is satisfied.

## Lessons for the next plan

- A write into a work dir first checks `heimdall runs` for a live run in it.
- A rewrite's seam must never share a path with a real backup.
- A dry run must not call a command whose `--plan` writes (Implementation_Issues H2).
- A fake in a test has the real type. A patch goes where the name is looked up, or it patches nothing.
